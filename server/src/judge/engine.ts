// 채점 엔진: 컴파일 → 케이스별 격리 실행 → 판정
import { execFileSync } from "node:child_process";
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { config } from "../config.ts";
import { buildSource } from "./codegen.ts";
import { display, get, parseJson, stringify, type JVal } from "./json.ts";
import { runSandbox, type SandboxReport } from "./sandbox.ts";
import { valuesEqual, type Signature } from "./types.ts";

export type Verdict = "pass" | "fail" | "tle" | "mle" | "rte" | "input_error" | "error";

export interface CaseInput {
  input: JVal; // 인자 배열
  expected: JVal;
}

export interface CaseResult {
  verdict: Verdict;
  timeMs: number | null; // solution 함수 실행 시간
  memMb: number;
  expected: string;
  actual?: string;
  stdout: string;
  stderr: string;
  detail?: string;
}

export interface CompileResult {
  ok: boolean;
  message: string; // 컴파일 에러 메시지
  warnings: string; // 성공 시 경고(-Wall)
  ms: number;
}

export interface JudgeRequest {
  code: string;
  signature: Signature;
  flags?: string;
  cases: CaseInput[];
  timeLimitMs: number;
  memoryLimitMb?: number;
  stackLimitMb?: number;
  label?: string; // 진행 상황에 표시할 이름 (예: "문제 2")
}

export interface JudgeResult {
  compile: CompileResult;
  results: CaseResult[];
}

// ---------------- 컴파일 옵션 ----------------
const FLAG_RULES = [
  /^-std=(c|gnu)\+\+(11|14|17|20|23|2a|2b)$/,
  /^-O[0-3sg]?$/,
  /^-W(?![lap],)[A-Za-z0-9+=-]*$/,
  /^-w$/,
  /^-[DU][A-Za-z_]\w*(=[\w.]*)?$/,
  /^-g[0-3]?$/,
  /^-f(no-)?[a-z0-9-]+$/,
  /^-pedantic(-errors)?$/,
];

export function parseFlags(flags: string | undefined): string[] {
  const toks = (flags ?? config.defaultFlags).trim().split(/\s+/).filter(Boolean);
  for (const t of toks) {
    if (!FLAG_RULES.some((r) => r.test(t))) throw new FlagError(`허용되지 않는 컴파일 옵션: ${t}`);
  }
  return toks;
}
export class FlagError extends Error {}
export class BusyError extends Error {}

/** PCH 캐시 키: 코드 생성에 영향을 주는 옵션만 */
function pchKey(flags: string[]): string {
  const rel = flags.filter((f) => !/^-W|^-w$|^-pedantic/.test(f));
  if (!rel.some((f) => f.startsWith("-std="))) rel.push("-std=gnu++17"); // g++ 13 기본값
  return rel.sort().join(" ").replace(/[^A-Za-z0-9+=.-]+/g, "_");
}

// ---------------- 초기화 ----------------
let cxxPath = "";
let stdcxxHeader = "";
const dirs = { work: "", include: "", pch: "", jobs: "" };
const pchState = new Map<string, "building" | "ready" | "failed">();

function mkdir(p: string, mode: number) {
  fs.mkdirSync(p, { recursive: true });
  fs.chmodSync(p, mode);
}

export function initEngine() {
  cxxPath = execFileSync("sh", ["-c", `command -v ${config.cxx}`]).toString().trim();
  if (!cxxPath) throw new Error(`${config.cxx}를 찾을 수 없습니다`);
  dirs.work = config.workDir;
  dirs.include = path.join(dirs.work, "include");
  dirs.pch = path.join(dirs.work, "pch");
  dirs.jobs = path.join(dirs.work, "jobs");
  mkdir(dirs.work, 0o711);
  mkdir(dirs.include, 0o755);
  mkdir(dirs.pch, 0o755);
  fs.rmSync(dirs.jobs, { recursive: true, force: true });
  mkdir(dirs.jobs, 0o711);
  fs.copyFileSync(config.harnessHeader, path.join(dirs.include, "judge.hpp"));
  fs.chmodSync(path.join(dirs.include, "judge.hpp"), 0o644);
  if (!fs.existsSync(config.runbox)) throw new Error(`runbox가 없습니다: ${config.runbox} (make -C native 실행 필요)`);
  // bits/stdc++.h 위치 찾기
  const h = execFileSync("sh", ["-c", `echo '#include <bits/stdc++.h>' | ${cxxPath} -std=c++17 -H -E -x c++ - 2>&1 >/dev/null | head -1`])
    .toString()
    .trim()
    .replace(/^\.\s*/, "");
  stdcxxHeader = fs.existsSync(h) ? h : "";
}

/** bits/stdc++.h 미리 컴파일. 끝날 때까지 기다리지 않아도 된다(없으면 일반 컴파일). */
export function ensurePch(flags: string[]): Promise<void> {
  const key = pchKey(flags);
  if (!stdcxxHeader || pchState.has(key)) return Promise.resolve();
  pchState.set(key, "building");
  const dir = path.join(dirs.pch, key, "bits");
  mkdir(path.join(dirs.pch, key), 0o755);
  mkdir(dir, 0o755);
  const rel = flags.filter((f) => !/^-W|^-w$|^-pedantic/.test(f));
  const tmp = path.join(dir, `stdc++.h.gch.tmp${process.pid}`);
  return new Promise((resolve) => {
    import("node:child_process").then(({ execFile }) => {
      execFile(cxxPath, [...rel, "-x", "c++-header", stdcxxHeader, "-o", tmp], (err) => {
        if (err) {
          pchState.set(key, "failed");
        } else {
          fs.renameSync(tmp, path.join(dir, "stdc++.h.gch"));
          fs.chmodSync(path.join(dir, "stdc++.h.gch"), 0o644);
          pchState.set(key, "ready");
        }
        resolve();
      });
    });
  });
}

// ---------------- 컴파일 (캐시) ----------------
interface Built {
  dir: string;
  result: CompileResult;
}
const cache = new Map<string, Built>();
const CACHE_MAX = 16;

function readText(p: string, max = 64 * 1024): string {
  try {
    const fd = fs.openSync(p, "r");
    const buf = Buffer.alloc(max);
    const n = fs.readSync(fd, buf, 0, max, 0);
    const size = fs.fstatSync(fd).size;
    fs.closeSync(fd);
    let s = buf.subarray(0, n).toString("utf8");
    if (size > max) s += `\n... (${size - max}바이트 생략)`;
    return s;
  } catch {
    return "";
  }
}

function cleanDiagnostics(text: string, dir: string): string {
  return text
    .split(dir + "/").join("")
    .split(dirs.include + "/").join("")
    .split("\n")
    .filter((l) => !/^In file included from main\.cpp:\d+[:,]$/.test(l))
    .filter((l) => !/^\s+from main\.cpp:\d+[:,]$/.test(l))
    .join("\n")
    .trim();
}

export async function compile(code: string, sig: Signature, flagsStr?: string): Promise<Built> {
  const flags = parseFlags(flagsStr);
  const key = crypto
    .createHash("sha256")
    .update(JSON.stringify([code, sig, flags]))
    .digest("hex")
    .slice(0, 24);
  const hit = cache.get(key);
  if (hit && fs.existsSync(hit.dir)) {
    cache.delete(key);
    cache.set(key, hit);
    return hit;
  }

  const dir = path.join(dirs.jobs, key);
  fs.rmSync(dir, { recursive: true, force: true });
  mkdir(dir, 0o777); // 샌드박스 사용자가 a.out을 쓸 수 있게
  fs.writeFileSync(path.join(dir, "solution.cpp"), buildSource(code, sig), { mode: 0o644 });

  const pk = pchKey(flags);
  const incs: string[] = [];
  if (pchState.get(pk) === "ready") incs.push(`-I${path.join(dirs.pch, pk)}`);
  incs.push(`-I${dirs.include}`);
  const t0 = Date.now();
  const rep = await runSandbox({
    mode: "compile",
    cwd: dir,
    argv: [cxxPath, ...flags, "-Wall", "-fdiagnostics-color=never", "-fmax-errors=30", ...incs, "solution.cpp", "-o", "a.out"],
    timeMs: config.compileTimeMs,
    memMb: config.compileMemMb,
    stackMb: 64,
    fsizeMb: 256,
    stdoutPath: path.join(dir, "compile.out"),
    stderrPath: path.join(dir, "compile.err"),
  });
  const ms = Date.now() - t0;
  const err = cleanDiagnostics(readText(path.join(dir, "compile.err")), dir);
  let result: CompileResult;
  if (rep.status === "exited" && rep.code === 0 && fs.existsSync(path.join(dir, "a.out"))) {
    result = { ok: true, message: "", warnings: err, ms };
  } else if (rep.status === "timeout") {
    result = { ok: false, message: `컴파일 시간 초과 (${config.compileTimeMs / 1000}초)\n${err}`.trim(), warnings: "", ms };
  } else if (rep.status === "error") {
    result = { ok: false, message: `채점기 오류: ${rep.message}`, warnings: "", ms };
  } else {
    result = { ok: false, message: err || `컴파일 실패 (${rep.status} ${rep.code || rep.signal})`, warnings: "", ms };
  }
  if (pchState.get(pk) === undefined) void ensurePch(flags);

  const built = { dir, result };
  cache.set(key, built);
  while (cache.size > CACHE_MAX) {
    const [oldKey, old] = cache.entries().next().value as [string, Built];
    cache.delete(oldKey);
    fs.rmSync(old.dir, { recursive: true, force: true });
  }
  return built;
}

// ---------------- 실행 ----------------
const SIGNALS: Record<number, string> = {
  4: "SIGILL (잘못된 명령어 — return 누락 등 정의되지 않은 동작)",
  6: "SIGABRT (abort — 처리되지 않은 예외, assert 실패, 메모리 부족 등)",
  7: "SIGBUS (잘못된 메모리 접근)",
  8: "SIGFPE (산술 오류 — 0으로 나누기 등)",
  9: "SIGKILL (강제 종료)",
  11: "SIGSEGV (잘못된 메모리 접근 — 배열 범위 밖, 스택 오버플로 등)",
  24: "SIGXCPU (CPU 시간 초과)",
  25: "SIGXFSZ (출력 크기 제한 초과)",
};

/**
 * 메모리 판정: 실제로 쓴 메모리(최대 RSS)가 제한을 넘으면 메모리 초과.
 * 가상 주소 공간 제한(RLIMIT_AS)은 폭주를 막는 안전장치로 넉넉하게 둔다.
 */
export const addressSpaceMb = (memLimitMb: number) => Math.max(memLimitMb * 2, memLimitMb + 256);

function interpret(rep: SandboxReport, resText: string, stderr: string, sig: Signature, expected: JVal, limitMs: number, memLimitMb: number) {
  const usedMb = Math.round((rep.maxRssKb / 1024) * 100) / 100;
  const base = { memMb: usedMb };
  if (rep.status === "error") return { ...base, verdict: "error" as Verdict, timeMs: null, detail: `채점기 오류: ${rep.message}` };
  if (usedMb > memLimitMb || (rep.status === "signaled" && rep.signal === 6 && /bad_alloc/.test(stderr))) {
    const how = usedMb > memLimitMb ? `사용 ${usedMb.toFixed(1)}MB` : "할당 실패(std::bad_alloc)";
    return { ...base, verdict: "mle" as Verdict, timeMs: null, detail: `메모리 초과 (${how} / 제한 ${memLimitMb}MB)` };
  }
  if (rep.status === "timeout" || (rep.status === "signaled" && rep.signal === 24) || (rep.status === "signaled" && rep.signal === 9 && rep.cpuMs >= limitMs)) {
    return { ...base, verdict: "tle" as Verdict, timeMs: null, detail: `실행 시간 ${limitMs / 1000}초 초과로 강제 종료` };
  }
  if (rep.status === "signaled") {
    let detail = `신호 ${rep.signal}: ${SIGNALS[rep.signal] ?? "알 수 없는 신호"}`;
    if (rep.signal === 25) detail = `출력 크기 제한 초과 (${config.outputLimitMb}MB)`;
    return { ...base, verdict: "rte" as Verdict, timeMs: null, detail };
  }
  // exited
  let res: JVal | undefined;
  try {
    const line = resText.trim().split("\n").pop();
    if (line) res = parseJson(line);
  } catch {
    res = undefined;
  }
  if (rep.code === 97 && res && get(res, "ok")?.k === "bool") {
    const e = get(res, "error");
    return { ...base, verdict: "input_error" as Verdict, timeMs: null, detail: `입력 형식 오류: ${e?.k === "str" ? e.v : "?"}` };
  }
  if (rep.code !== 0) {
    return { ...base, verdict: "rte" as Verdict, timeMs: null, detail: `종료 코드 ${rep.code}` };
  }
  const ok = res && get(res, "ok");
  const result = res && get(res, "result");
  const ns = res && get(res, "ns");
  if (!ok || ok.k !== "bool" || !ok.v || !result) {
    return { ...base, verdict: "rte" as Verdict, timeMs: null, detail: "solution이 값을 반환하기 전에 프로그램이 종료되었습니다 (exit 호출 등)" };
  }
  const timeMs = ns?.k === "num" ? Number(ns.v) / 1e6 : null;
  const pass = valuesEqual(result, expected, sig.returnType);
  return { ...base, verdict: (pass ? "pass" : "fail") as Verdict, timeMs, actual: display(result) };
}

export async function runCase(dir: string, sig: Signature, c: CaseInput, limitMs: number, memMb: number, stackMb: number): Promise<CaseResult> {
  const io = fs.mkdtempSync(path.join(dir, "io-"));
  fs.chmodSync(io, 0o700);
  try {
    const p = (n: string) => path.join(io, n);
    fs.writeFileSync(p("in.json"), stringify(c.input), { mode: 0o600 });
    const rep = await runSandbox({
      mode: "run",
      cwd: dir,
      argv: [path.join(dir, "a.out")],
      timeMs: limitMs,
      memMb: addressSpaceMb(memMb),
      stackMb,
      stdinPath: p("in.json"),
      stdoutPath: p("out.txt"),
      stderrPath: p("err.txt"),
      resultPath: p("res.json"),
    });
    const stdout = readText(p("out.txt"), 4096);
    const stderr = readText(p("err.txt"), 4096);
    const r = interpret(rep, readText(p("res.json"), 32 * 1024 * 1024), stderr, sig, c.expected, limitMs, memMb);
    return { ...r, expected: display(c.expected), stdout, stderr };
  } finally {
    fs.rmSync(io, { recursive: true, force: true });
  }
}

// ---------------- 대기열 ----------------
let chain: Promise<unknown> = Promise.resolve();
let pending = 0;

export function enqueue<T>(job: () => Promise<T>): Promise<T> {
  if (pending >= config.maxQueue) return Promise.reject(new BusyError("채점 대기열이 가득 찼습니다. 잠시 후 다시 시도하세요."));
  pending++;
  const p = chain.then(job).finally(() => pending--);
  chain = p.catch(() => undefined);
  return p;
}

/** 지금 채점 중인 작업의 진행 상황 (화면 표시용). 채점 중이 아니면 null */
export interface Progress {
  label?: string;
  done: number;
  total: number;
}
let current: Progress | null = null;
export const progress = () => current;

// ---------------- 시간 초과가 이어질 때 ----------------
// 무한루프 코드는 케이스마다 시간 제한(보통 10초)을 다 채워서, 숨은 케이스 30개면 5분이 걸린다.
// 그래서 한 케이스가 제한 시간을 넘기면
//   1) 나머지를 먼저 PROBE_MS씩만 돌려 금방 끝나는 케이스부터 판정하고
//   2) 남은 케이스를 입력이 작은 것부터 제한 시간을 다 주고 다시 돌린다. (느려도 끝나는 케이스는 통과해야 한다)
//   3) 여기서도 제한 시간을 넘기는 케이스가 나오면
//      - 끝난 케이스가 하나도 없으면 완전한 무한루프이므로 나머지는 시간 초과로 본다.
//      - 끝난 케이스가 있으면 나머지가 RETRY_TOTAL_MS를 나눠 쓴다. (시간 안에 끝난 케이스가 쓴 시간은 빼지 않는다)
const PROBE_MS = 500; // 정답 풀이는 모든 문제에서 케이스당 50ms 안에 끝난다
const RETRY_TOTAL_MS = 30_000;
const PROBE_MIN_LIMIT_MS = 2000; // 제한 시간이 이보다 짧으면 그냥 모두 끝까지 돌린다

export async function runAll(
  cases: CaseInput[],
  limitMs: number,
  run: (c: CaseInput, limitMs: number) => Promise<CaseResult>,
  onDone: () => void = () => undefined,
): Promise<CaseResult[]> {
  const results: CaseResult[] = new Array(cases.length);
  const pending: number[] = [];
  let overLimit = 0; // 제한 시간을 끝까지 주고도 넘긴 케이스 수
  let finished = false; // 시간 안에 끝난 케이스가 있는지 (맞았는지와는 상관없음)
  for (let i = 0; i < cases.length; i++) {
    const probe = overLimit > 0 && limitMs >= PROBE_MIN_LIMIT_MS;
    results[i] = await run(cases[i], probe ? PROBE_MS : limitMs);
    const tle = results[i].verdict === "tle";
    if (!tle) finished = true;
    if (tle && probe) pending.push(i);
    else {
      if (tle) overLimit++;
      onDone();
    }
  }
  const size = new Map(pending.map((i) => [i, stringify(cases[i].input).length]));
  pending.sort((a, b) => size.get(a)! - size.get(b)!);
  let left = RETRY_TOTAL_MS;
  for (const [k, i] of pending.entries()) {
    let given = PROBE_MS;
    if (overLimit < 2) given = limitMs;
    else if (finished) given = Math.max(PROBE_MS, Math.min(limitMs, left / (pending.length - k)));
    if (given > PROBE_MS) results[i] = await run(cases[i], given);
    if (results[i].verdict !== "tle") finished = true;
    else if (overLimit < 2) overLimit++;
    else {
      if (given > PROBE_MS) left -= given;
      if (given < limitMs)
        results[i].detail = `${(given / 1000).toFixed(1)}초까지만 실행 (다른 케이스가 이미 제한 시간 ${limitMs / 1000}초를 넘김)`;
    }
    onDone();
  }
  return results;
}

export function judge(req: JudgeRequest): Promise<JudgeResult> {
  const flags = parseFlags(req.flags); // 대기열에 넣기 전에 옵션 검사
  void flags;
  return enqueue(async () => {
    const p: Progress = { label: req.label, done: 0, total: req.cases.length };
    current = p;
    try {
      const built = await compile(req.code, req.signature, req.flags);
      if (!built.result.ok) return { compile: built.result, results: [] };
      const results = await runAll(
        req.cases,
        req.timeLimitMs,
        (c, limitMs) => runCase(built.dir, req.signature, c, limitMs, req.memoryLimitMb ?? config.runMemMb, req.stackLimitMb ?? config.runStackMb),
        () => p.done++,
      );
      return { compile: built.result, results };
    } finally {
      current = null;
    }
  });
}

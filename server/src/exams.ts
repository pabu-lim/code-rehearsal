// 시험 진행 상태와 기록. ~/.code-rehearsal/exams/<id>.json 에 저장한다.
import crypto from "node:crypto";
import fs from "node:fs";
import path from "node:path";
import { clockNow } from "./clock.ts";
import { config } from "./config.ts";
import { starterCode } from "./judge/codegen.ts";
import { judge, type CaseResult, type CompileResult } from "./judge/engine.ts";
import { display, parseJson } from "./judge/json.ts";
import { checkValue } from "./judge/types.ts";
import { getMeta, isTaken } from "./liveState.ts";
import { loadSet, type Problem, type ProblemSet } from "./problems.ts";
import { noteStep, type StepRecord } from "./steps.ts";

export type Mode = "real" | "practice";

export interface SubmissionCase extends CaseResult {
  input: string; // 표시용 입력값 (리포트에서만 공개)
}
export interface Submission {
  at: number;
  code: string;
  flags: string;
  auto: boolean; // 시험 종료 시 자동 제출
  compile: CompileResult;
  passed: number;
  total: number;
  score: number;
  cases: SubmissionCase[];
}
/** 코드 실행 한 번의 기록 (코치용 '풀이 과정'에 쓴다) */
export interface RunCase {
  custom: boolean; // 내가 추가한 테스트 케이스인지
  verdict: CaseResult["verdict"];
  timeMs: number | null;
  input?: string; // 추가한 케이스만 (입출력 예는 지문에 있음)
  expected?: string; // 추가한 케이스이거나 실패한 경우만
  actual?: string;
  detail?: string;
}
export interface RunRecord {
  at: number;
  code: string;
  compile: { ok: boolean; message: string };
  cases: RunCase[];
}
export interface ProblemRecord {
  id: string;
  title: string;
  maxScore: number;
  statement: string;
  starter: string;
  code: string;
  codeSavedAt: number;
  changedAt?: number; // 코드가 마지막으로 바뀐 시각 (codeSavedAt은 같은 코드를 다시 저장해도 바뀐다)
  firstOpenedAt: number | null;
  runCount: number;
  lastRunWarnings: string;
  submissions: Submission[];
  runs?: RunRecord[]; // 코드 실행할 때마다의 코드와 결과 (이 기능을 넣기 전 기록에는 없음)
  steps?: StepRecord[]; // 실행·제출 사이의 중간 기록 (자동)
  custom?: CustomCase[]; // 추가한 테스트 케이스 (다른 기기에서 이어서 풀 때도 쓰도록)
}
export interface Exam {
  id: string;
  setId: string;
  setName: string;
  mode: Mode;
  flags: string;
  startedAt: number;
  durationMs: number;
  endedAt: number | null;
  endReason: "manual" | "timeout" | null;
  problems: ProblemRecord[];
  pauses?: { start: number; end: number | null }[]; // 일시정지 구간 (end가 null이면 일시정지 중)
  visits?: { at: number; pid: string }[]; // 문제를 옮겨 다닌 순서 (같은 문제를 연달아 연 것은 한 번)
  owner?: string; // 시험을 본 닉네임
  retryOf?: string; // '다시 풀기' 세션이면 원래 시험 id (시간 제한 없음, 기록 목록·진행 중 시험에 포함하지 않음)
  syncedTo?: string; // 클라우드에 올린 닉네임 (올렸으면)
  device?: string; // 클라우드에 마지막으로 올린 기기 (임의의 id)
  clock?: number; // 그 기기의 시계 차이 (클라우드 시각 - 기기 시각, ms)
  handoffs?: number[]; // 다른 기기에서 이어받은 시각들
}

/** 진행 중인 시험이 바뀔 때마다 불린다 (live.ts가 클라우드 자동 저장을 건다) */
export const hooks = { changed: (_id: string, _urgent: boolean): void => undefined };

const GRACE_MS = 60_000;

/** 기록·리포트용으로 긴 값은 앞부분만 보관 (비교는 전체 값으로 이미 끝남) */
const CLIP = 3000;
function clip(s: string): string {
  return s.length > CLIP ? `${s.slice(0, CLIP)} …(전체 ${s.length.toLocaleString()}자 중 일부)` : s;
}
const dir = () => path.join(config.dataDir, "exams");

export function save(e: Exam) {
  if (!/^[\w-]+$/.test(e.id)) throw new HttpError(400, "잘못된 시험 id");
  fs.mkdirSync(dir(), { recursive: true });
  const p = path.join(dir(), `${e.id}.json`);
  const tmp = `${p}.tmp`;
  fs.writeFileSync(tmp, JSON.stringify(e));
  fs.renameSync(tmp, p);
}

export function loadExam(id: string): Exam {
  if (!/^[\w-]+$/.test(id)) throw new HttpError(400, "잘못된 시험 id");
  const p = path.join(dir(), `${id}.json`);
  if (!fs.existsSync(p)) throw new HttpError(404, "시험 기록이 없습니다");
  return JSON.parse(fs.readFileSync(p, "utf8"));
}

export function listExams(): Exam[] {
  if (!fs.existsSync(dir())) return [];
  return fs
    .readdirSync(dir())
    .filter((f) => f.endsWith(".json"))
    .map((f) => {
      try {
        return JSON.parse(fs.readFileSync(path.join(dir(), f), "utf8")) as Exam;
      } catch {
        return null;
      }
    })
    .filter((e): e is Exam => e !== null)
    .sort((a, b) => b.startedAt - a.startedAt);
}

export class HttpError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

/** now까지 일시정지했던 시간의 합 */
export function pausedMs(e: Exam, now = clockNow()): number {
  return (e.pauses ?? []).reduce((a, p) => a + Math.max(0, Math.min(p.end ?? now, now) - p.start), 0);
}
export const isPaused = (e: Exam) => (e.pauses ?? []).some((p) => p.end === null);
/** 시험이 끝나는 시각 (일시정지한 시간만큼 뒤로 밀림. 일시정지 중이면 지금 재개한다고 보고 계산) */
export const isRetry = (e: Exam) => !!e.retryOf;
export const deadline = (e: Exam, now = clockNow()) =>
  isRetry(e) ? Number.MAX_SAFE_INTEGER : e.startedAt + e.durationMs + pausedMs(e, now);

// 문제 세트 캐시 (파일이 바뀌면 서버 재시작 없이 다시 읽도록 매번 읽는다 — 작으므로 충분히 빠름)
function problemOf(set: ProblemSet, id: string): Problem {
  const p = set.problems.find((x) => x.id === id);
  if (!p) throw new HttpError(404, `문제 ${id}가 세트에 없습니다`);
  return p;
}

/** 진행 중인 시험. 다른 기기가 이어받은 시험(isTaken)은 이 기기 것이 없을 때만 돌려준다 */
export function activeExam(): Exam | null {
  const live = listExams().filter((x) => x.endedAt === null && !isRetry(x));
  return live.find((x) => !isTaken(x.id)) ?? live[0] ?? null;
}

export function createExam(setId: string, mode: Mode, flags: string, durationMin: number | undefined, owner: string): Exam {
  const cur = activeExam();
  if (cur && !isTaken(cur.id)) throw new HttpError(409, "진행 중인 시험이 있습니다. 먼저 종료하세요.");
  const set = loadSet(setId);
  const now = clockNow();
  const e: Exam = {
    id: new Date(now).toISOString().replace(/[-:T]/g, "").slice(0, 14) + "-" + crypto.randomBytes(3).toString("hex"),
    setId,
    setName: set.name,
    mode,
    flags,
    startedAt: now,
    durationMs: Math.round((durationMin ?? set.timeLimitMin) * 60_000),
    endedAt: null,
    endReason: null,
    owner: owner || undefined,
    problems: set.problems.map((p) => {
      const starter = starterCode(p.signature);
      return {
        id: p.id,
        title: p.title,
        maxScore: p.score,
        statement: p.statement,
        starter,
        code: starter,
        codeSavedAt: now,
        firstOpenedAt: null,
        runCount: 0,
        lastRunWarnings: "",
        submissions: [],
      };
    }),
  };
  save(e);
  hooks.changed(e.id, true);
  return e;
}

/** 다른 기기가 이어받은 시험은 이 기기에서 더 바꿀 수 없다 */
export const TAKEN_STATUS = 423;
function assertMine(id: string) {
  if (isTaken(id)) throw new HttpError(TAKEN_STATUS, "다른 기기에서 이어서 풀고 있는 시험입니다");
}

function rec(e: Exam, pid: string): ProblemRecord {
  const r = e.problems.find((p) => p.id === pid);
  if (!r) throw new HttpError(404, `문제 ${pid}가 시험에 없습니다`);
  return r;
}

function assertOpen(e: Exam, grace = 0) {
  assertMine(e.id);
  if (e.endedAt !== null) throw new HttpError(409, "이미 종료된 시험입니다");
  if (isPaused(e)) throw new HttpError(409, "일시정지 중입니다. [계속하기]를 누른 뒤 다시 시도하세요.");
  if (clockNow() > deadline(e) + grace) throw new HttpError(409, "시험 시간이 끝났습니다");
}

export function pauseExam(id: string): Exam {
  const e = loadExam(id);
  if (isRetry(e)) throw new HttpError(409, "다시 풀기에는 시간 제한이 없습니다");
  assertMine(id);
  if (e.endedAt !== null) throw new HttpError(409, "이미 종료된 시험입니다");
  if (clockNow() > deadline(e)) throw new HttpError(409, "시험 시간이 끝났습니다");
  if (!isPaused(e)) {
    e.pauses = [...(e.pauses ?? []), { start: clockNow(), end: null }];
    save(e);
    hooks.changed(id, true);
  }
  return e;
}

export function resumeExam(id: string): Exam {
  const e = loadExam(id);
  assertMine(id);
  if (e.endedAt !== null) throw new HttpError(409, "이미 종료된 시험입니다");
  const p = (e.pauses ?? []).find((x) => x.end === null);
  if (p) {
    p.end = clockNow();
    save(e);
    hooks.changed(id, true);
  }
  return e;
}

export function markOpened(id: string, pid: string): Exam {
  const e = loadExam(id);
  const r = rec(e, pid);
  if (e.endedAt !== null) return e;
  assertMine(id);
  const now = clockNow();
  let changed = false;
  if (r.firstOpenedAt === null) {
    r.firstOpenedAt = now;
    changed = true;
  }
  if (e.visits?.at(-1)?.pid !== pid) {
    e.visits = [...(e.visits ?? []), { at: now, pid }];
    changed = true;
  }
  if (changed) {
    save(e);
    hooks.changed(id, false);
  }
  return e;
}

export function saveCode(id: string, pid: string, code: string, at: number): Exam {
  const e = loadExam(id);
  if (e.endedAt !== null) return e;
  assertMine(id);
  const r = rec(e, pid);
  if (at >= r.codeSavedAt) {
    const changed = r.code !== code;
    if (changed) {
      noteStep(r, code, at, r.firstOpenedAt ?? e.startedAt);
      r.changedAt = at;
    }
    r.code = code;
    r.codeSavedAt = at;
    save(e);
    if (changed) hooks.changed(id, false);
  }
  return e;
}

/** 추가한 테스트 케이스 저장 (값의 형식은 실행할 때 검사한다) */
export function saveCustom(id: string, pid: string, custom: CustomCase[]) {
  const e = loadExam(id);
  if (e.endedAt !== null) return;
  assertMine(id);
  rec(e, pid).custom = custom;
  save(e);
  hooks.changed(id, false);
}

export interface CustomCase {
  input: string[]; // 매개변수별 JSON 텍스트
  output: string;
}

export async function runInExam(id: string, pid: string, code: string, custom: CustomCase[]) {
  const e = loadExam(id);
  assertOpen(e, GRACE_MS);
  const set = loadSet(e.setId);
  const p = problemOf(set, pid);
  const customCases = custom.map((c, i) => {
    const where = `추가한 테스트 ${i + 1}`;
    if (!Array.isArray(c.input) || c.input.length !== p.signature.params.length)
      throw new HttpError(400, `${where}: 매개변수 ${p.signature.params.length}개를 모두 입력하세요`);
    const input = c.input.map((t, j) => {
      let v;
      try {
        v = parseJson(String(t));
      } catch (err) {
        throw new HttpError(400, `${where} ${p.signature.params[j].name}: JSON 형식 오류 (${(err as Error).message})`);
      }
      const msg = checkValue(v, p.signature.params[j].type);
      if (msg) throw new HttpError(400, `${where} ${p.signature.params[j].name}: ${msg}`);
      return v;
    });
    let expected;
    try {
      expected = parseJson(String(c.output));
    } catch (err) {
      throw new HttpError(400, `${where} 기댓값: JSON 형식 오류 (${(err as Error).message})`);
    }
    const msg = checkValue(expected, p.signature.returnType);
    if (msg) throw new HttpError(400, `${where} 기댓값: ${msg}`);
    return { input: { k: "arr" as const, v: input }, expected };
  });
  const cases = [...p.examples, ...customCases];
  const r = await judge({
    code,
    signature: p.signature,
    flags: e.flags,
    cases,
    timeLimitMs: p.timeLimitSec * 1000,
    memoryLimitMb: p.memoryLimitMb,
  });
  // 실행 횟수, 코드 저장, 경고(리포트용) 기록
  assertMine(id); // 실행하는 사이에 다른 기기가 이어받았을 수 있다
  const e2 = loadExam(id);
  const pr = rec(e2, pid);
  pr.runCount++;
  pr.code = code;
  pr.codeSavedAt = clockNow();
  pr.lastRunWarnings = r.compile.warnings;
  const short = (x: string | undefined, n = 500) => (x === undefined ? undefined : x.length > n ? `${x.slice(0, n)} …(전체 ${x.length.toLocaleString()}자 중 일부)` : x);
  (pr.runs ??= []).push({
    at: pr.codeSavedAt,
    code,
    compile: { ok: r.compile.ok, message: short(r.compile.message, 2000) ?? "" },
    cases: r.results.map((c, i) => {
      const custom = i >= p.examples.length;
      const show = custom || c.verdict !== "pass";
      return {
        custom,
        verdict: c.verdict,
        timeMs: c.timeMs,
        input: custom && cases[i].input.k === "arr" ? short(cases[i].input.v.map(display).join(", ")) : undefined,
        expected: show ? short(c.expected) : undefined,
        actual: show ? short(c.actual) : undefined,
        detail: c.verdict === "pass" ? undefined : short(c.detail),
      };
    }),
  });
  save(e2);
  hooks.changed(id, true);
  return {
    // 경고는 시험 중 숨김 (다시 풀기에서는 보여 줌)
    compile: { ok: r.compile.ok, message: r.compile.message, warnings: isRetry(e2) ? r.compile.warnings : undefined },
    results: r.results.map((c, i) => ({
      ...c,
      expected: clip(c.expected),
      actual: c.actual === undefined ? undefined : clip(c.actual),
      input: cases[i].input.k === "arr" ? cases[i].input.v.map((v) => clip(display(v))) : [],
      custom: i >= p.examples.length,
    })),
  };
}

async function grade(e: Exam, pid: string, code: string, auto: boolean): Promise<Submission> {
  const set = loadSet(e.setId);
  const p = problemOf(set, pid);
  const r = await judge({
    code,
    signature: p.signature,
    flags: e.flags,
    cases: p.hidden,
    timeLimitMs: p.timeLimitSec * 1000,
    memoryLimitMb: p.memoryLimitMb,
    label: `문제 ${e.problems.findIndex((x) => x.id === pid) + 1}`,
  });
  const passed = r.results.filter((c) => c.verdict === "pass").length;
  const total = p.hidden.length;
  return {
    at: clockNow(),
    code,
    flags: e.flags,
    auto,
    compile: r.compile,
    passed,
    total,
    score: total ? Math.round((passed / total) * p.score * 100) / 100 : 0,
    cases: r.results.map((c, i) => ({
      ...c,
      input: clip(p.hidden[i].input.k === "arr" ? p.hidden[i].input.v.map(display).join(", ") : ""),
      expected: clip(c.expected),
      actual: c.actual === undefined ? undefined : clip(c.actual),
    })),
  };
}

export async function submit(id: string, pid: string, code: string) {
  const e = loadExam(id);
  assertOpen(e, GRACE_MS);
  const sub = await grade(e, pid, code, false);
  assertMine(id);
  const e2 = loadExam(id);
  const pr = rec(e2, pid);
  pr.submissions.push(sub);
  pr.code = code;
  pr.codeSavedAt = clockNow();
  save(e2);
  hooks.changed(id, true);
  if (e2.mode === "real") return { mode: "real" as const, at: sub.at };
  if (isRetry(e2)) {
    // 다시 풀기: 시험이 끝났으므로 실패한 케이스의 입력·기댓값·내 출력과 경고까지 공개
    return {
      mode: "practice" as const,
      at: sub.at,
      compile: { ok: sub.compile.ok, message: sub.compile.message, warnings: sub.compile.warnings },
      passed: sub.passed,
      total: sub.total,
      score: sub.score,
      maxScore: pr.maxScore,
      cases: sub.cases.map((c) => ({ ...c, reveal: true })),
    };
  }
  // 연습 모드: 케이스별 결과 공개(숨은 케이스의 입력·기댓값·출력은 시험 중 보내지 않음)
  return {
    mode: "practice" as const,
    at: sub.at,
    compile: { ok: sub.compile.ok, message: sub.compile.message },
    passed: sub.passed,
    total: sub.total,
    score: sub.score,
    maxScore: pr.maxScore,
    cases: sub.cases.map((c) => ({ verdict: c.verdict, timeMs: c.timeMs, memMb: c.memMb, detail: c.verdict === "tle" || c.verdict === "mle" || c.verdict === "rte" ? c.detail : undefined })),
  };
}

const finishing = new Map<string, Promise<Exam>>();

/** 시험 종료: 각 문제의 마지막 코드가 마지막 제출과 다르면 자동 제출한 뒤 종료 */
export function finishExam(id: string, codes: Record<string, string>, reason: "manual" | "timeout"): Promise<Exam> {
  const running = finishing.get(id);
  if (running) return running;
  const job = (async () => {
    const e = loadExam(id);
    if (e.endedAt !== null) return e;
    assertMine(id);
    const now = clockNow();
    for (const p of e.pauses ?? []) if (p.end === null) p.end = now;
    for (const pr of e.problems) {
      const c = codes[pr.id];
      if (typeof c === "string" && c !== pr.code) {
        pr.code = c;
        pr.codeSavedAt = now;
      }
    }
    save(e);
    hooks.changed(id, true); // 채점이 오래 걸려도 마지막 코드는 먼저 클라우드에
    for (const pr of e.problems) {
      const last = pr.submissions.at(-1);
      const changed = last ? last.code !== pr.code : pr.code !== pr.starter;
      if (changed) pr.submissions.push(await grade(e, pr.id, pr.code, true));
    }
    assertMine(id); // 채점하는 사이에 다른 기기가 이어받았으면 그쪽 기록을 따른다
    e.endedAt = reason === "timeout" ? Math.min(now, deadline(e)) : now;
    e.endReason = reason;
    save(e);
    return e;
  })().finally(() => finishing.delete(id));
  finishing.set(id, job);
  return job;
}

/** 제한 시간이 graceMs 넘게 지났는데 아직 종료되지 않은 시험인지 (브라우저를 닫아 둔 경우) */
export const isExpired = (e: Exam, graceMs = 5_000) => e.endedAt === null && !isPaused(e) && clockNow() > deadline(e) + graceMs;

export function deleteExam(id: string) {
  const e = loadExam(id);
  fs.rmSync(path.join(dir(), `${e.id}.json`), { force: true });
  fs.rmSync(path.join(dir(), `${retryId(e.id)}.json`), { force: true }); // 이 시험의 '다시 풀기'도 함께 삭제
}

// ---------- 다시 풀기 ----------
const retryId = (id: string) => `${id}-retry`;

/** 이 시험의 '다시 풀기' 세션 (이 PC에 없으면 null) */
export function findRetry(id: string): Exam | null {
  try {
    return loadExam(retryId(id));
  } catch (err) {
    if (err instanceof HttpError && err.status === 404) return null;
    throw err;
  }
}

/** 끝난 시험을 최종 코드에서 시간 제한 없이 다시 풀기. 이미 있으면 이어서 */
export function createRetry(orig: Exam): Exam {
  if (orig.endedAt === null) throw new HttpError(409, "시험이 끝난 뒤에 다시 풀 수 있습니다");
  if (isRetry(orig)) return orig;
  const id = retryId(orig.id);
  if (fs.existsSync(path.join(dir(), `${id}.json`))) return loadExam(id);
  const now = clockNow();
  const e: Exam = {
    id,
    setId: orig.setId,
    setName: orig.setName,
    mode: "practice",
    flags: orig.flags,
    startedAt: now,
    durationMs: 0,
    endedAt: null,
    endReason: null,
    owner: orig.owner,
    retryOf: orig.id,
    problems: orig.problems.map((p) => {
      const finalCode = p.submissions.at(-1)?.code ?? p.code;
      return {
        id: p.id,
        title: p.title,
        maxScore: p.maxScore,
        statement: p.statement,
        starter: finalCode, // [초기화]하면 시험 때 최종 코드로
        code: finalCode,
        codeSavedAt: now,
        firstOpenedAt: null,
        runCount: 0,
        lastRunWarnings: "",
        submissions: [],
      };
    }),
  };
  save(e);
  return e;
}

// ---------- 화면용 변환 ----------
/** 시험 중에는 제출 결과를 숨긴다(연습 모드는 케이스별 판정만) */
export function publicExam(e: Exam) {
  const done = e.endedAt !== null || isRetry(e);
  return {
    ...e,
    serverNow: clockNow(),
    deadline: deadline(e),
    paused: isPaused(e),
    elsewhere: e.endedAt === null && isTaken(e.id), // 다른 기기에서 진행 중
    savedAt: getMeta(e.id).savedAt,
    pausedMs: pausedMs(e, e.endedAt ?? clockNow()),
    problems: e.problems.map((p) => ({
      ...p,
      lastRunWarnings: done ? p.lastRunWarnings : undefined,
      runs: done ? p.runs : undefined,
      steps: done ? p.steps : undefined,
      submissions: p.submissions.map((s) => {
        if (done) return s;
        if (e.mode === "real") return { at: s.at, auto: s.auto };
        return {
          at: s.at,
          auto: s.auto,
          passed: s.passed,
          total: s.total,
          score: s.score,
          compile: { ok: s.compile.ok, message: s.compile.message, warnings: "", ms: s.compile.ms },
          cases: s.cases.map((c) => ({ verdict: c.verdict, timeMs: c.timeMs, memMb: c.memMb })),
        };
      }),
    })),
  };
}

export function examSummary(e: Exam) {
  const scores = e.problems.map((p) => p.submissions.at(-1)?.score ?? 0);
  return {
    id: e.id,
    setId: e.setId,
    setName: e.setName,
    mode: e.mode,
    startedAt: e.startedAt,
    endedAt: e.endedAt,
    durationMs: e.durationMs,
    score: e.endedAt !== null ? scores.reduce((a, b) => a + b, 0) : null,
    maxScore: e.problems.reduce((a, p) => a + p.maxScore, 0),
    owner: e.owner,
  };
}
export type ExamSummary = ReturnType<typeof examSummary>;

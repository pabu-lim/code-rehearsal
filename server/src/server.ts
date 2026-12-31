// 로컬 채점기 HTTP 서버: 화면(web/dist)과 API를 함께 제공한다.
import { execFileSync } from "node:child_process";
import crypto from "node:crypto";
import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { clockNow, syncClock } from "./clock.ts";
import { config, INSTALLED_RUNBOX, ROOT } from "./config.ts";
import {
  activeExam,
  createExam,
  createRetry,
  deleteExam,
  examSummary,
  findRetry,
  finishExam,
  HttpError,
  listExams,
  loadExam,
  markOpened,
  pauseExam,
  publicExam,
  resumeExam,
  runInExam,
  save,
  saveCode,
  saveCustom,
  submit,
  type Mode,
} from "./exams.ts";
import { starterCode } from "./judge/codegen.ts";
import { BusyError, ensurePch, FlagError, initEngine, parseFlags, progress } from "./judge/engine.ts";
import { display, stringify } from "./judge/json.ts";
import { check, dropTakenCopies, flush, hurry, liveStatus, pushEnded, resolveActive, startLive, syncOn, takeover } from "./live.ts";
import { clearMeta, isTaken } from "./liveState.ts";
import { listSetIds, loadSet } from "./problems.ts";
import {
  deleteRemote,
  getNickname,
  getRemote,
  listRemote,
  NICK_RE,
  setNickname,
  status as syncStatus,
  syncConfig,
  syncErrorMessage,
} from "./sync.ts";
import type { Exam } from "./exams.ts";

// ---------- 채점기 정보 (버전, 격리 실행기 재설치 필요 여부) ----------
function versionInfo() {
  try {
    const [hash, date] = execFileSync("git", ["-C", ROOT, "log", "-1", "--format=%h|%cs"], { stdio: ["ignore", "pipe", "ignore"] })
      .toString()
      .trim()
      .split("|");
    return { hash, date };
  } catch {
    return { hash: "", date: "" };
  }
}
const VERSION = versionInfo();

function runboxStatus(): "ok" | "outdated" | "missing" {
  const stamp = path.join(path.dirname(INSTALLED_RUNBOX), "runbox.src-sha256");
  if (!fs.existsSync(INSTALLED_RUNBOX) || !fs.existsSync(stamp)) return "missing";
  const src = crypto.createHash("sha256").update(fs.readFileSync(path.join(ROOT, "native/runbox.c"))).digest("hex");
  return fs.readFileSync(stamp, "utf8").trim() === src ? "ok" : "outdated";
}
const RUNBOX = runboxStatus();

/** 응답을 보내고 진행 중인 시험을 클라우드에 저장한 뒤 프로세스를 끝낸다. 75 = start.sh가 git pull 후 다시 켬 */
const EXIT_RESTART = 75;
let server: http.Server | null = null;
function exitSoon(code: number, delayMs = 300) {
  setTimeout(() => {
    // 저장하는 동안 화면이 '다시 켜졌다'고 착각하지 않도록 새 요청부터 막는다
    server?.close();
    server?.closeAllConnections();
    void flush(3000).finally(() => process.exit(code));
  }, delayMs);
}

// ---------- 기록 동기화 ----------
async function history() {
  const { exam: active } = await resolveActive();
  const nick = getNickname();
  const local = listExams().filter((e) => !e.retryOf && (!e.owner || !nick || e.owner === nick));
  const items = new Map<string, ReturnType<typeof examSummary> & { where: "local" | "cloud" | "both" }>();
  for (const e of local) items.set(e.id, { ...examSummary(e), where: "local" });
  let syncError = "";
  if (syncOn()) {
    try {
      for (const e of local) if (e.endedAt !== null && e.syncedTo !== nick) await pushEnded(e.id);
      const remote = (await listRemote(nick)).filter((r) => r.endedAt !== null); // 진행 중인 시험은 active로 따로
      const remoteIds = new Set(remote.map((r) => r.id));
      // 클라우드에 올린 적이 있는데 사라진 기록 = 다른 PC에서 삭제함 → 이 PC 사본도 삭제
      for (const e of local) {
        if (e.endedAt !== null && e.syncedTo === nick && !remoteIds.has(e.id)) {
          deleteExam(e.id);
          items.delete(e.id);
        }
      }
      for (const r of remote) {
        const l = items.get(r.id);
        items.set(r.id, l ? { ...l, where: "both" } : { ...r, owner: nick, where: "cloud" });
      }
    } catch (err) {
      syncError = syncErrorMessage(err);
    }
  }
  return { items: [...items.values()].sort((a, b) => b.startedAt - a.startedAt), syncError, active: active && publicExam(active) };
}

async function loadExamAnywhere(id: string): Promise<Exam> {
  try {
    return loadExam(id);
  } catch (err) {
    if (!(err instanceof HttpError) || err.status !== 404 || !syncOn()) throw err;
    let remote: Exam | undefined;
    try {
      remote = (await getRemote(getNickname(), id))?.exam;
      if (remote && remote.endedAt === null) {
        await check(); // 다른 기기에서 진행 중인 시험은 잠긴 사본으로 받는다
        return loadExam(id);
      }
    } catch (e) {
      throw new HttpError(502, syncErrorMessage(e));
    }
    if (!remote) throw err;
    remote.syncedTo = getNickname();
    save(remote); // 이 PC에도 보관
    return remote;
  }
}

/** 계정(닉네임) 단위 코치용 자료: 끝난 시험 전체(클라우드 포함) + 다시 풀기 + 문제 유형 태그 */
async function coachData() {
  const { items, syncError } = await history();
  const exams: Exam[] = [];
  const failed: string[] = [];
  for (const it of items) {
    if (it.endedAt === null) continue;
    try {
      exams.push(await loadExamAnywhere(it.id));
    } catch {
      failed.push(it.id);
    }
  }
  const ids = new Set(exams.map((e) => e.id));
  const retries = listExams().filter((e) => e.retryOf && ids.has(e.retryOf));
  const tags: Record<string, string[]> = {};
  for (const setId of new Set(exams.map((e) => e.setId))) {
    try {
      for (const p of loadSet(setId).problems) tags[`${setId}/${p.id}`] = p.tags;
    } catch {
      // 지금은 없는 세트
    }
  }
  return {
    nickname: getNickname(),
    exams: exams.sort((a, b) => a.startedAt - b.startedAt).map(publicExam),
    retries: retries.map(publicExam),
    tags,
    syncError,
    failed,
  };
}

function pushInBackground(e: Exam) {
  void pushEnded(e.id).catch(syncErrorMessage);
}

const ALLOWED_HOSTS = new Set([`localhost:${config.port}`, `127.0.0.1:${config.port}`]);

const MIME: Record<string, string> = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".ttf": "font/ttf",
  ".woff2": "font/woff2",
  ".ico": "image/x-icon",
};

function send(res: http.ServerResponse, status: number, body: unknown) {
  const data = JSON.stringify(body);
  res.writeHead(status, { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" });
  res.end(data);
}

async function readBody(req: http.IncomingMessage): Promise<Record<string, unknown>> {
  const chunks: Buffer[] = [];
  let size = 0;
  for await (const c of req) {
    size += (c as Buffer).length;
    if (size > 4 * 1024 * 1024) throw new HttpError(413, "요청이 너무 큽니다");
    chunks.push(c as Buffer);
  }
  if (!chunks.length) return {};
  try {
    return JSON.parse(Buffer.concat(chunks).toString("utf8"));
  } catch {
    throw new HttpError(400, "JSON 형식 오류");
  }
}

const str = (v: unknown, name: string): string => {
  if (typeof v !== "string") throw new HttpError(400, `${name}이(가) 필요합니다`);
  return v;
};

function publicSet(id: string) {
  const s = loadSet(id);
  return {
    id: s.id,
    name: s.name,
    timeLimitMin: s.timeLimitMin,
    problems: s.problems.map((p) => ({
      id: p.id,
      title: p.title,
      score: p.score,
      timeLimitSec: p.timeLimitSec,
      signature: p.signature,
      statement: p.statement,
      starter: starterCode(p.signature),
      // 입출력 예만 공개 (숨은 케이스는 보내지 않음)
      examples: p.examples.map((c) => ({
        input: c.input.k === "arr" ? c.input.v.map(stringify) : [],
        output: stringify(c.expected),
        inputDisplay: c.input.k === "arr" ? c.input.v.map(display) : [],
        outputDisplay: display(c.expected),
      })),
    })),
  };
}

async function api(req: http.IncomingMessage, res: http.ServerResponse, url: URL) {
  const m = req.method ?? "GET";
  const parts = url.pathname.split("/").filter(Boolean).slice(1); // "api" 제거
  const body = m === "GET" ? {} : await readBody(req);

  if (m === "GET" && parts[0] === "health") {
    return send(res, 200, { ok: true, now: clockNow(), version: VERSION, runbox: RUNBOX });
  }
  if (m === "GET" && parts[0] === "progress") return send(res, 200, progress());
  if (m === "GET" && parts[0] === "sets" && parts.length === 1) {
    const sets = listSetIds().map((id) => {
      try {
        const s = loadSet(id);
        return {
          id,
          name: s.name,
          timeLimitMin: s.timeLimitMin,
          problemCount: s.problems.length,
          totalScore: s.problems.reduce((a, p) => a + p.score, 0),
        };
      } catch (e) {
        return { id, name: id, error: (e as Error).message };
      }
    });
    return send(res, 200, sets);
  }
  if (m === "GET" && parts[0] === "sets" && parts.length === 2) {
    return send(res, 200, publicSet(parts[1]));
  }
  if (m === "POST" && parts[0] === "admin" && (parts[1] === "restart" || parts[1] === "shutdown")) {
    send(res, 200, { ok: true });
    console.log(`[${new Date().toISOString()}] 사이트에서 ${parts[1] === "restart" ? "업데이트 후 다시 시작" : "종료"} 요청`);
    exitSoon(parts[1] === "restart" ? EXIT_RESTART : 0);
    return;
  }
  if (parts[0] === "profile") {
    if (m === "POST") {
      const nick = str(body.nickname, "nickname").trim();
      if (!NICK_RE.test(nick)) throw new HttpError(400, "닉네임은 2~30자의 한글·영문·숫자·-·_ 만 쓸 수 있습니다");
      const cur = activeExam();
      if (cur && !isTaken(cur.id)) throw new HttpError(409, "진행 중인 시험이 끝난 뒤 바꿀 수 있습니다");
      if (nick !== getNickname()) dropTakenCopies();
      setNickname(nick);
    }
    return send(res, 200, {
      nickname: getNickname(),
      sync: { configured: syncConfig() !== null, lastOkAt: syncStatus.lastOkAt, lastError: syncStatus.lastError },
    });
  }
  if (parts[0] === "exams") {
    if (m === "GET" && parts.length === 1) {
      return send(res, 200, await history());
    }
    if (m === "GET" && parts[1] === "coach") {
      return send(res, 200, await coachData());
    }
    if (m === "GET" && parts[1] === "active") {
      // quick: 이 PC 기록만 바로 (첫 화면을 빨리 그리기 위해. 클라우드와 맞춘 결과는 /api/exams가 함께 준다)
      const e = url.searchParams.has("quick") ? activeExam() : (await resolveActive()).exam;
      return send(res, 200, e && publicExam(e));
    }
    if (m === "POST" && parts.length === 1) {
      const mode = body.mode === "practice" ? "practice" : ("real" as Mode);
      const flags = typeof body.flags === "string" && body.flags.trim() ? body.flags.trim() : config.defaultFlags;
      parseFlags(flags);
      void ensurePch(parseFlags(flags));
      const dur = typeof body.durationMin === "number" && body.durationMin > 0 ? body.durationMin : undefined;
      const nick = getNickname();
      if (!nick) throw new HttpError(400, "먼저 닉네임을 정하세요");
      const { exam: cur, cloudOk } = await resolveActive();
      // 클라우드에 연결되지 않을 때는 다른 기기의 시험 때문에 막지 않는다
      if (cur && isTaken(cur.id) && cloudOk)
        throw new HttpError(409, "다른 기기에서 진행 중인 시험이 있습니다. 첫 화면에서 이어서 풀거나 종료한 뒤 시작하세요.");
      return send(res, 200, publicExam(createExam(str(body.setId, "setId"), mode, flags, dur, nick)));
    }
    const id = parts[1];
    if (!id) throw new HttpError(404, "없는 경로");
    if (m === "GET" && parts.length === 2) {
      let e = await loadExamAnywhere(id);
      if (e.endedAt === null && !e.retryOf) {
        await resolveActive(); // 시간이 지났으면 종료, 다른 기기에서 끝났으면 받아 온다
        e = await loadExamAnywhere(id);
      }
      if (e.endedAt !== null) pushInBackground(e);
      return send(res, 200, publicExam(e));
    }
    if (m === "DELETE" && parts.length === 2) {
      let local: Exam | null = null;
      try {
        local = loadExam(id);
      } catch {
        local = null;
      }
      if (local && local.endedAt === null) throw new HttpError(409, "진행 중인 시험은 삭제할 수 없습니다");
      clearMeta(id);
      if (syncOn() && (!local || !local.owner || local.owner === getNickname())) {
        try {
          await deleteRemote(getNickname(), id);
        } catch (e) {
          throw new HttpError(502, `클라우드 기록 삭제 실패: ${syncErrorMessage(e)}`);
        }
      }
      if (local) deleteExam(id);
      return send(res, 200, { ok: true });
    }
    if (m === "GET" && parts[2] === "live") {
      return send(res, 200, await liveStatus(id));
    }
    if (m === "POST" && parts[2] === "takeover") {
      const e = await takeover(id);
      return send(res, 200, publicExam(e));
    }
    if (m === "POST" && parts[2] === "cases") {
      const cases = body.cases as { input: string[]; output: string }[];
      const ok =
        Array.isArray(cases) &&
        cases.length <= 30 &&
        cases.every((c) => Array.isArray(c?.input) && c.input.every((x) => typeof x === "string") && typeof c.output === "string");
      if (!ok || JSON.stringify(cases).length > 300_000) throw new HttpError(400, "추가 테스트 케이스가 너무 많거나 형식이 잘못되었습니다");
      saveCustom(id, str(body.problemId, "problemId"), cases);
      return send(res, 200, { ok: true });
    }
    if (m === "GET" && parts.length === 3 && parts[2] === "retry") {
      const r = findRetry(id);
      return send(res, 200, r ? publicExam(r) : null);
    }
    if (m === "POST" && parts[2] === "retry") {
      return send(res, 200, publicExam(createRetry(await loadExamAnywhere(id))));
    }
    if (m === "POST" && (parts[2] === "pause" || parts[2] === "resume")) {
      return send(res, 200, publicExam(parts[2] === "pause" ? pauseExam(id) : resumeExam(id)));
    }
    if (m === "POST" && parts[2] === "open") {
      markOpened(id, str(body.problemId, "problemId"));
      return send(res, 200, { ok: true });
    }
    if (m === "POST" && parts[2] === "code") {
      saveCode(id, str(body.problemId, "problemId"), str(body.code, "code"), Number(body.at) || clockNow());
      if (body.leaving === true) hurry(id);
      return send(res, 200, { ok: true });
    }
    if (m === "POST" && parts[2] === "run") {
      const custom = Array.isArray(body.custom) ? (body.custom as { input: string[]; output: string }[]) : [];
      if (custom.length > 30) throw new HttpError(400, "추가 테스트 케이스는 30개까지입니다");
      return send(res, 200, await runInExam(id, str(body.problemId, "problemId"), str(body.code, "code"), custom));
    }
    if (m === "POST" && parts[2] === "submit") {
      return send(res, 200, await submit(id, str(body.problemId, "problemId"), str(body.code, "code")));
    }
    if (m === "POST" && parts[2] === "finish") {
      const codes = (body.codes && typeof body.codes === "object" ? body.codes : {}) as Record<string, string>;
      await check(); // 다른 기기가 이어받아 풀고 있는 시험을 여기서 끝내지 않도록
      const e = await finishExam(id, codes, body.reason === "timeout" ? "timeout" : "manual");
      pushInBackground(e);
      return send(res, 200, publicExam(e));
    }
  }
  throw new HttpError(404, "없는 경로");
}

function serveStatic(res: http.ServerResponse, url: URL) {
  const root = path.resolve(config.webDir);
  let p = path.resolve(root, "." + decodeURIComponent(url.pathname));
  if (!p.startsWith(root)) p = path.join(root, "index.html");
  if (!fs.existsSync(p) || fs.statSync(p).isDirectory()) p = path.join(root, "index.html");
  if (!fs.existsSync(p)) {
    res.writeHead(500, { "content-type": "text/plain; charset=utf-8" });
    res.end("화면 파일(web/dist)이 없습니다. README의 설치 방법을 확인하세요.");
    return;
  }
  const ext = path.extname(p);
  res.writeHead(200, {
    "content-type": MIME[ext] ?? "application/octet-stream",
    "cache-control": p.includes(`${path.sep}assets${path.sep}`) ? "public, max-age=31536000, immutable" : "no-cache",
  });
  fs.createReadStream(p).pipe(res);
}

export function createServer() {
  return http.createServer(async (req, res) => {
    // 다른 웹사이트가 내 PC의 채점기를 쓰지 못하게:
    // Host 확인(DNS 리바인딩 방지) + 쓰기 요청은 같은 출처와 전용 헤더 필요(CSRF 방지)
    const host = req.headers.host ?? "";
    if (!ALLOWED_HOSTS.has(host)) {
      res.writeHead(403).end("forbidden host");
      return;
    }
    const url = new URL(req.url ?? "/", `http://${host}`);
    if (url.pathname.startsWith("/api/")) {
      if (req.method !== "GET") {
        const origin = req.headers.origin;
        if (req.headers["x-code-rehearsal"] !== "1" || (origin && !ALLOWED_HOSTS.has(origin.replace(/^https?:\/\//, "")))) {
          send(res, 403, { error: "허용되지 않은 요청" });
          return;
        }
      }
      syncClock(req.headers["x-now"]);
      try {
        await api(req, res, url);
      } catch (e) {
        const status = e instanceof HttpError ? e.status : e instanceof BusyError ? 429 : e instanceof FlagError ? 400 : 500;
        if (status === 500) console.error(e);
        send(res, status, { error: (e as Error).message });
      }
      return;
    }
    serveStatic(res, url);
  });
}

if (import.meta.url === `file://${process.argv[1]}`) {
  initEngine();
  void ensurePch(parseFlags(undefined));
  // 문제 세트를 미리 읽어 캐시해 둔다 (큰 tests.json도 첫 화면이 빠르게)
  setTimeout(() => {
    for (const id of listSetIds()) {
      try {
        loadSet(id);
      } catch {
        // 형식 오류는 첫 화면에서 표시
      }
    }
  }, 0);
  void startLive();
  // 창을 닫거나 Ctrl+C로 끌 때도 진행 중인 시험을 저장하고 끝낸다
  for (const sig of ["SIGINT", "SIGTERM", "SIGHUP"] as const) process.once(sig, () => exitSoon(0, 0));
  server = createServer();
  server.listen(config.port, config.host, () => {
    console.log(`코드 리허설 채점기 실행 중: http://localhost:${config.port}`);
    console.log(`  문제 폴더: ${config.problemsDir}`);
    console.log(`  기록 폴더: ${config.dataDir}`);
  });
}

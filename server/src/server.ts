// 로컬 채점기 HTTP 서버: 화면(web/dist)과 API를 함께 제공한다.
import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { config } from "./config.ts";
import {
  activeExam,
  createExam,
  deleteExam,
  examSummary,
  expireIfNeeded,
  finishExam,
  HttpError,
  listExams,
  loadExam,
  markOpened,
  publicExam,
  runInExam,
  saveCode,
  submit,
  type Mode,
} from "./exams.ts";
import { starterCode } from "./judge/codegen.ts";
import { BusyError, ensurePch, FlagError, initEngine, parseFlags } from "./judge/engine.ts";
import { display, stringify } from "./judge/json.ts";
import { listSetIds, loadSet } from "./problems.ts";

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
    return send(res, 200, { ok: true, now: Date.now() });
  }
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
  if (parts[0] === "exams") {
    if (m === "GET" && parts.length === 1) {
      await expireIfNeeded(activeExam());
      return send(res, 200, listExams().map(examSummary));
    }
    if (m === "GET" && parts[1] === "active") {
      const e = await expireIfNeeded(activeExam());
      return send(res, 200, e && e.endedAt === null ? publicExam(e) : null);
    }
    if (m === "POST" && parts.length === 1) {
      const mode = body.mode === "practice" ? "practice" : ("real" as Mode);
      const flags = typeof body.flags === "string" && body.flags.trim() ? body.flags.trim() : config.defaultFlags;
      parseFlags(flags);
      void ensurePch(parseFlags(flags));
      const dur = typeof body.durationMin === "number" && body.durationMin > 0 ? body.durationMin : undefined;
      return send(res, 200, publicExam(createExam(str(body.setId, "setId"), mode, flags, dur)));
    }
    const id = parts[1];
    if (!id) throw new HttpError(404, "없는 경로");
    if (m === "GET" && parts.length === 2) {
      const e = await expireIfNeeded(loadExam(id));
      return send(res, 200, publicExam(e!));
    }
    if (m === "DELETE" && parts.length === 2) {
      const e = loadExam(id);
      if (e.endedAt === null) throw new HttpError(409, "진행 중인 시험은 삭제할 수 없습니다");
      deleteExam(id);
      return send(res, 200, { ok: true });
    }
    if (m === "POST" && parts[2] === "open") {
      markOpened(id, str(body.problemId, "problemId"));
      return send(res, 200, { ok: true });
    }
    if (m === "POST" && parts[2] === "code") {
      saveCode(id, str(body.problemId, "problemId"), str(body.code, "code"), Number(body.at) || Date.now());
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
      const e = await finishExam(id, codes, body.reason === "timeout" ? "timeout" : "manual");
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
  createServer().listen(config.port, config.host, () => {
    console.log(`코드 리허설 채점기 실행 중: http://localhost:${config.port}`);
    console.log(`  문제 폴더: ${config.problemsDir}`);
    console.log(`  기록 폴더: ${config.dataDir}`);
  });
}

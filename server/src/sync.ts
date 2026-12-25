// 시험 기록 클라우드 동기화 (Firebase Cloud Firestore, REST API).
// 닉네임별로 users/{닉네임}/exams/{시험id} 문서 하나에 시험 기록 전체(gzip 압축)를 저장한다.
// 설정: 저장소 루트의 sync.config.json  {"projectId": "..."}  (없으면 동기화 꺼짐)
import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";
import { config, ROOT } from "./config.ts";
import type { Exam } from "./exams.ts";

interface SyncConfig {
  projectId: string;
  apiKey?: string;
}

export function syncConfig(): SyncConfig | null {
  const p = process.env.CR_SYNC_CONFIG ?? path.join(ROOT, "sync.config.json");
  try {
    const c = JSON.parse(fs.readFileSync(p, "utf8")) as SyncConfig;
    return c.projectId ? c : null;
  } catch {
    return null;
  }
}

// ---------- 닉네임 (PC별 저장) ----------
const profilePath = () => path.join(config.dataDir, "profile.json");
export const NICK_RE = /^(?!__)[\p{L}\p{N}_-]{2,30}$/u; // "__"로 시작하는 ID는 Firestore 예약어

export function getNickname(): string {
  try {
    return String(JSON.parse(fs.readFileSync(profilePath(), "utf8")).nickname ?? "");
  } catch {
    return "";
  }
}
export function setNickname(nick: string) {
  fs.mkdirSync(config.dataDir, { recursive: true });
  fs.writeFileSync(profilePath(), JSON.stringify({ nickname: nick }));
}

// ---------- 상태 ----------
export const status = { lastOkAt: 0, lastError: "" };
const ok = () => {
  status.lastOkAt = Date.now();
  status.lastError = "";
};

// ---------- Firestore REST ----------
function base(c: SyncConfig): string {
  const emu = process.env.FIRESTORE_EMULATOR_HOST; // 테스트용 (예: 127.0.0.1:8080)
  const host = emu ? `http://${emu}` : "https://firestore.googleapis.com";
  return `${host}/v1/projects/${encodeURIComponent(c.projectId)}/databases/(default)/documents`;
}

class SyncError extends Error {}

async function fsCall(method: string, docPath: string, query: [string, string][] = [], body?: unknown) {
  const c = syncConfig();
  if (!c) throw new SyncError("동기화 설정 없음");
  const q = new URLSearchParams(query);
  if (c.apiKey) q.set("key", c.apiKey);
  const url = `${base(c)}/${docPath}${q.size ? `?${q}` : ""}`;
  let res: Response;
  try {
    res = await fetch(url, {
      method,
      headers: body ? { "content-type": "application/json" } : {},
      body: body ? JSON.stringify(body) : undefined,
      signal: AbortSignal.timeout(10_000),
    });
  } catch (e) {
    throw new SyncError(`클라우드에 연결할 수 없습니다 (${(e as Error).message})`);
  }
  if (res.status === 404 && method !== "PATCH") return null;
  const data = (await res.json().catch(() => ({}))) as Record<string, unknown>;
  if (!res.ok) {
    const msg = (data.error as { message?: string } | undefined)?.message ?? `HTTP ${res.status}`;
    throw new SyncError(`클라우드 오류: ${msg}`);
  }
  return data;
}

const docPath = (nick: string, id?: string) =>
  `users/${encodeURIComponent(nick)}/exams${id ? `/${encodeURIComponent(id)}` : ""}`;

type FsValue = { stringValue?: string; integerValue?: string; doubleValue?: number; nullValue?: null; bytesValue?: string };
const str = (v: string): FsValue => ({ stringValue: v });
const int = (v: number | null): FsValue => (v === null ? { nullValue: null } : { integerValue: String(Math.round(v)) });
const dbl = (v: number | null): FsValue => (v === null ? { nullValue: null } : { doubleValue: v });
const num = (v: FsValue | undefined): number | null =>
  v?.integerValue !== undefined ? Number(v.integerValue) : v?.doubleValue !== undefined ? v.doubleValue : null;

const MAX_BYTES = 900_000; // Firestore 문서 한도 1MiB

/** 시험 기록을 압축. 너무 크면 오래된 제출의 입력값·출력부터 덜어낸다. */
function pack(e: Exam): Buffer {
  const attempt = (x: Exam) => zlib.gzipSync(Buffer.from(JSON.stringify(x)), { level: 9 });
  let buf = attempt(e);
  if (buf.length <= MAX_BYTES) return buf;
  const slim: Exam = structuredClone(e);
  for (const p of slim.problems)
    p.submissions.forEach((s, i) => {
      for (const c of s.cases) {
        c.stdout = "";
        c.stderr = "";
        if (i < p.submissions.length - 1) c.input = "(생략)";
      }
    });
  buf = attempt(slim);
  if (buf.length <= MAX_BYTES) return buf;
  for (const p of slim.problems) for (const s of p.submissions) for (const c of s.cases) if (c.input.length > 2000) c.input = c.input.slice(0, 2000) + " …(생략)";
  // 코드(제출·실행 기록의 code)는 끝까지 남기고, 실행 기록의 입출력 값만 덜어낸다
  for (const p of slim.problems) for (const r of p.runs ?? []) for (const c of r.cases) c.input = c.expected = c.actual = undefined;
  return attempt(slim);
}

function scoreOf(e: Exam) {
  return e.problems.reduce((a, p) => a + (p.submissions.at(-1)?.score ?? 0), 0);
}

export async function pushExam(nick: string, e: Exam) {
  const fields: Record<string, FsValue> = {
    schema: int(1),
    setId: str(e.setId),
    setName: str(e.setName),
    mode: str(e.mode),
    startedAt: int(e.startedAt),
    endedAt: int(e.endedAt),
    durationMs: int(e.durationMs),
    score: dbl(e.endedAt !== null ? scoreOf(e) : null),
    maxScore: dbl(e.problems.reduce((a, p) => a + p.maxScore, 0)),
    updatedAt: int(Date.now()),
    data: { bytesValue: pack(e).toString("base64") },
  };
  await fsCall("PATCH", docPath(nick, e.id), [], { fields });
  ok();
}

export interface RemoteSummary {
  id: string;
  setId: string;
  setName: string;
  mode: "real" | "practice";
  startedAt: number;
  endedAt: number | null;
  durationMs: number;
  score: number | null;
  maxScore: number;
}

export async function listRemote(nick: string): Promise<RemoteSummary[]> {
  const out: RemoteSummary[] = [];
  let token = "";
  const mask = ["setId", "setName", "mode", "startedAt", "endedAt", "durationMs", "score", "maxScore"];
  for (let page = 0; page < 20; page++) {
    const q: [string, string][] = [["pageSize", "300"], ...mask.map((m) => ["mask.fieldPaths", m] as [string, string])];
    if (token) q.push(["pageToken", token]);
    const data = (await fsCall("GET", docPath(nick), q)) as {
      documents?: { name: string; fields: Record<string, FsValue> }[];
      nextPageToken?: string;
    } | null;
    for (const d of data?.documents ?? []) {
      const f = d.fields ?? {};
      out.push({
        id: decodeURIComponent(d.name.split("/").pop() ?? ""),
        setId: f.setId?.stringValue ?? "",
        setName: f.setName?.stringValue ?? "",
        mode: f.mode?.stringValue === "practice" ? "practice" : "real",
        startedAt: num(f.startedAt) ?? 0,
        endedAt: num(f.endedAt),
        durationMs: num(f.durationMs) ?? 0,
        score: num(f.score),
        maxScore: num(f.maxScore) ?? 0,
      });
    }
    token = data?.nextPageToken ?? "";
    if (!token) break;
  }
  ok();
  return out;
}

export async function getRemote(nick: string, id: string): Promise<Exam | null> {
  const d = (await fsCall("GET", docPath(nick, id))) as { fields?: Record<string, FsValue> } | null;
  ok();
  const b = d?.fields?.data?.bytesValue;
  if (!b) return null;
  return JSON.parse(zlib.gunzipSync(Buffer.from(b, "base64")).toString("utf8")) as Exam;
}

export async function deleteRemote(nick: string, id: string) {
  await fsCall("DELETE", docPath(nick, id));
  ok();
}

export function syncErrorMessage(e: unknown): string {
  const m = (e as Error).message;
  status.lastError = m;
  return m;
}

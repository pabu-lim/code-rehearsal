import type { CoachData } from "./accountReport";
import type { CustomCase, Exam, History, LiveStatus, Profile, Progress, ProblemSet, RunResponse, SetSummary, SubmitResponse } from "./types";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

/** 채점기(WSL)의 시계는 절전 뒤에 틀릴 수 있어, 요청마다 이 PC(브라우저)의 시각을 알려 준다 */
const clock = () => ({ "x-now": String(Date.now()) });

async function call<T>(method: string, url: string, body?: unknown): Promise<T> {
  let res: Response;
  try {
    res = await fetch(url, {
      method,
      headers: { ...clock(), ...(method === "GET" ? {} : { "content-type": "application/json", "x-code-rehearsal": "1" }) },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError(0, "채점기에 연결할 수 없습니다. 채점기가 켜져 있는지 확인하세요.");
  }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new ApiError(res.status, (data as { error?: string }).error ?? `오류 ${res.status}`);
  return data as T;
}

export interface Health {
  ok: boolean;
  now: number;
  version: { hash: string; date: string };
  runbox: "ok" | "outdated" | "missing";
}

export const api = {
  health: () => call<Health>("GET", "/api/health"),
  restart: () => call("POST", "/api/admin/restart"),
  shutdown: () => call("POST", "/api/admin/shutdown"),
  /** 지금 채점 중인 작업의 진행 상황 */
  progress: () => call<Progress | null>("GET", "/api/progress"),
  sets: () => call<SetSummary[]>("GET", "/api/sets"),
  set: (id: string) => call<ProblemSet>("GET", `/api/sets/${encodeURIComponent(id)}`),
  exams: () => call<History>("GET", "/api/exams"),
  profile: () => call<Profile>("GET", "/api/profile"),
  setNickname: (nickname: string) => call<Profile>("POST", "/api/profile", { nickname }),
  active: () => call<Exam | null>("GET", "/api/exams/active"),
  /** 이 PC에 있는 것만 바로 (클라우드 조회를 기다리지 않음) */
  activeQuick: () => call<Exam | null>("GET", "/api/exams/active?quick"),
  live: (id: string) => call<LiveStatus>("GET", `/api/exams/${id}/live`),
  takeover: (id: string) => call<Exam>("POST", `/api/exams/${id}/takeover`),
  saveCases: (id: string, problemId: string, cases: CustomCase[]) =>
    call("POST", `/api/exams/${id}/cases`, { problemId, cases }),
  exam: (id: string) => call<Exam>("GET", `/api/exams/${encodeURIComponent(id)}`),
  start: (setId: string, mode: "real" | "practice", flags: string, durationMin?: number) =>
    call<Exam>("POST", "/api/exams", { setId, mode, flags, durationMin }),
  open: (id: string, problemId: string) => call("POST", `/api/exams/${id}/open`, { problemId }),
  saveCode: (id: string, problemId: string, code: string, at: number) =>
    call("POST", `/api/exams/${id}/code`, { problemId, code, at }),
  /** 페이지를 떠날 때도 전송되도록 keepalive 사용. leaving: 클라우드에도 바로 저장 */
  saveCodeKeepalive: (id: string, problemId: string, code: string, at: number) => {
    void fetch(`/api/exams/${id}/code`, {
      method: "POST",
      keepalive: true,
      headers: { ...clock(), "content-type": "application/json", "x-code-rehearsal": "1" },
      body: JSON.stringify({ problemId, code, at, leaving: true }),
    }).catch(() => undefined);
  },
  run: (id: string, problemId: string, code: string, custom: CustomCase[]) =>
    call<RunResponse>("POST", `/api/exams/${id}/run`, { problemId, code, custom }),
  submit: (id: string, problemId: string, code: string) =>
    call<SubmitResponse>("POST", `/api/exams/${id}/submit`, { problemId, code }),
  finish: (id: string, codes: Record<string, string>, reason: "manual" | "timeout") =>
    call<Exam>("POST", `/api/exams/${id}/finish`, { codes, reason }),
  remove: (id: string) => call("DELETE", `/api/exams/${id}`),
  pause: (id: string) => call<Exam>("POST", `/api/exams/${id}/pause`),
  retry: (id: string) => call<Exam>("POST", `/api/exams/${id}/retry`),
  /** 이미 있는 '다시 풀기' 세션 (없으면 null, 새로 만들지 않음) */
  retryOf: (id: string) => call<Exam | null>("GET", `/api/exams/${encodeURIComponent(id)}/retry`),
  coach: () => call<CoachData>("GET", "/api/exams/coach"),
  resume: (id: string) => call<Exam>("POST", `/api/exams/${id}/resume`),
};

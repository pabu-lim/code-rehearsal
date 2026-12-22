import type { CaseResult, Verdict } from "./types";

export const VERDICT_LABEL: Record<Verdict, string> = {
  pass: "통과",
  fail: "실패",
  tle: "실패 (시간 초과)",
  mle: "실패 (메모리 초과)",
  rte: "실패 (런타임 에러)",
  input_error: "실패 (입력 형식 오류)",
  error: "채점기 오류",
};

export function caseLine(c: CaseResult): string {
  const t = c.timeMs === null ? "" : ` (${fmtMs(c.timeMs)}, ${c.memMb.toFixed(2)}MB)`;
  return `${VERDICT_LABEL[c.verdict]}${t}`;
}

export function fmtMs(ms: number): string {
  return `${ms < 0.01 ? "0.01" : ms.toFixed(2)}ms`;
}

export function fmtClock(ms: number): string {
  const s = Math.max(0, Math.floor(ms / 1000));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const sec = s % 60;
  return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}:${String(sec).padStart(2, "0")}`;
}

export function fmtTime(t: number): string {
  const d = new Date(t);
  const p = (n: number) => String(n).padStart(2, "0");
  return `${p(d.getHours())}:${p(d.getMinutes())}:${p(d.getSeconds())}`;
}

export function fmtDateTime(t: number): string {
  const d = new Date(t);
  const p = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`;
}

export function fmtDuration(ms: number): string {
  const totalSec = Math.max(0, Math.round(ms / 1000));
  const m = Math.floor(totalSec / 60);
  const s = totalSec % 60;
  if (m >= 60) return `${Math.floor(m / 60)}시간 ${m % 60}분`;
  return m ? `${m}분 ${s}초` : `${s}초`;
}

export function fmtScore(n: number): string {
  return Number.isInteger(n) ? n.toFixed(1) : (Math.round(n * 10) / 10).toFixed(1);
}

// ---- 테스트 케이스 입력 검사 (서버도 다시 검사함) ----
export function checkValue(text: string, type: string): string | null {
  let v: unknown;
  try {
    v = JSON.parse(text);
  } catch {
    return "JSON 형식이 아닙니다";
  }
  return checkParsed(v, type.replace(/\s*>\s*/g, ">").replace(/\s*<\s*/g, "<").trim());
}

function checkParsed(v: unknown, t: string): string | null {
  const m = /^vector<(.*)>$/.exec(t);
  if (m) {
    if (!Array.isArray(v)) return `${t}에는 배열이 필요합니다`;
    for (const e of v) {
      const r = checkParsed(e, m[1]);
      if (r) return r;
    }
    return null;
  }
  switch (t) {
    case "int":
      return Number.isInteger(v) && Math.abs(v as number) <= 2147483648 ? null : "int 정수가 필요합니다";
    case "long long":
      return Number.isInteger(v) ? null : "정수가 필요합니다";
    case "double":
      return typeof v === "number" ? null : "숫자가 필요합니다";
    case "bool":
      return typeof v === "boolean" ? null : "true 또는 false가 필요합니다";
    case "string":
      return typeof v === "string" ? null : '"따옴표로 감싼 문자열"이 필요합니다';
  }
  return null;
}

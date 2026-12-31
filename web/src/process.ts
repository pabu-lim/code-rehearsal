// 코치용 '풀이 과정': 코드 실행·제출할 때마다의 코드와 결과를 시간순으로 적어 사고 흐름을 보여 준다
import { diffCode } from "./diff";
import { fmtDateTime, fmtDuration, fmtScore, VERDICT_LABEL } from "./format";
import type { Exam, ProblemRecord, RunRecord, Submission } from "./types";

/** [a, b] 구간 안에서 일시정지했던 시간 */
export function pausedWithin(e: Exam, a: number, b: number): number {
  return (e.pauses ?? []).reduce((sum, p) => {
    const s = Math.max(a, p.start);
    const t = Math.min(b, p.end ?? b);
    return sum + Math.max(0, t - s);
  }, 0);
}

const problemNo = (e: Exam, pid: string) => e.problems.findIndex((p) => p.id === pid) + 1;

/** until까지 이 문제를 화면에 띄워 둔 시간 (일시정지 제외). 이동 기록이 없는 예전 시험은 null */
export function viewedMs(e: Exam, pid: string, until = e.endedAt ?? Date.now()): number | null {
  const v = e.visits;
  if (!v?.length) return null;
  return v.reduce((sum, x, i) => {
    if (x.pid !== pid) return sum;
    const end = Math.min(v[i + 1]?.at ?? until, until);
    return end > x.at ? sum + (end - x.at) - pausedWithin(e, x.at, end) : sum;
  }, 0);
}

/** "1번 (12분 3초) → 2번 (31분 20초) → 1번 (4분 10초)" — 3초 미만으로 스쳐 간 것은 뺀다 */
export function visitFlow(e: Exam): string {
  const v = e.visits ?? [];
  const last = e.endedAt ?? Date.now();
  const steps: { pid: string; ms: number }[] = [];
  v.forEach((x, i) => {
    const end = Math.min(v[i + 1]?.at ?? last, last);
    const ms = end - x.at - pausedWithin(e, x.at, end);
    if (ms < 3000) return;
    const prev = steps.at(-1);
    if (prev?.pid === x.pid) prev.ms += ms;
    else steps.push({ pid: x.pid, ms });
  });
  return steps.map((s) => `${problemNo(e, s.pid)}번 (${fmtDuration(s.ms)})`).join(" → ");
}

const clip = (s: string | undefined, n = 160) => {
  if (!s) return "";
  const one = s.replace(/\s*\n\s*/g, " ⏎ ");
  return one.length > n ? `${one.slice(0, n)} …(생략)` : one;
};
const fence = (lang: string, text: string) => {
  const f = text.includes("```") ? "````" : "```";
  return [f + lang, text.trimEnd(), f];
};

function runSummary(r: RunRecord): { head: string; lines: string[] } {
  if (!r.compile.ok) return { head: "컴파일 에러", lines: fence("", r.compile.message.slice(0, 800)) };
  const ex = r.cases.filter((c) => !c.custom);
  const cu = r.cases.filter((c) => c.custom);
  const ok = (cs: typeof r.cases) => cs.filter((c) => c.verdict === "pass").length;
  const lines: string[] = [];
  const values = (c: (typeof r.cases)[number]) =>
    `기댓값 \`${clip(c.expected)}\` / 내 출력 \`${c.actual === undefined ? "-" : clip(c.actual)}\`${c.detail ? ` / ${clip(c.detail)}` : ""}`;
  ex.forEach((c, i) => {
    if (c.verdict !== "pass") lines.push(`- 예 ${i + 1} ${VERDICT_LABEL[c.verdict]}: ${values(c)}`);
  });
  cu.forEach((c, i) => lines.push(`- 내가 추가한 테스트 ${i + 1} ${VERDICT_LABEL[c.verdict]}: 입력 \`${clip(c.input)}\` / ${values(c)}`));
  return { head: `입출력 예 ${ok(ex)}/${ex.length} 통과${cu.length ? `, 추가한 테스트 ${ok(cu)}/${cu.length} 통과` : ""}`, lines };
}

function submitSummary(s: Submission): { head: string; lines: string[] } {
  if (s.compile && !s.compile.ok) return { head: "컴파일 에러 (0점)", lines: fence("", (s.compile.message ?? "").slice(0, 800)) };
  const kinds = new Map<string, number>();
  for (const c of s.cases ?? []) if (c.verdict !== "pass") kinds.set(VERDICT_LABEL[c.verdict], (kinds.get(VERDICT_LABEL[c.verdict]) ?? 0) + 1);
  const why = [...kinds.entries()].map(([k, n]) => `${k} ${n}`).join(", ");
  return { head: `${fmtScore(s.score ?? 0)}점, 숨은 케이스 ${s.passed}/${s.total} 통과${why ? ` (${why})` : ""}`, lines: [] };
}

/**
 * 한 문제의 풀이 과정과 최종 코드.
 * - 제출한 코드는 모두 전체를 넣는다 (앞에 똑같은 코드를 이미 적었으면 어디인지만 적는다)
 * - 코드 실행은 첫 코드는 전체, 그다음부터는 직전 기록에서 바뀐 부분
 */
export function processLines(e: Exam, p: ProblemRecord, h: string): string[] {
  const retry = !!e.retryOf;
  const runs = p.runs ?? [];
  const events = [
    ...runs.map((r, i) => ({ at: r.at, code: r.code, name: `코드 실행 ${i + 1}`, submit: false, ...runSummary(r) })),
    ...p.submissions.map((s, i) => ({ at: s.at, code: s.code ?? "", name: `제출 ${i + 1}${s.auto ? " (시험 종료 때 자동 제출)" : ""}`, submit: true, ...submitSummary(s) })),
  ].sort((a, b) => a.at - b.at);

  const L: string[] = [];
  const base = retry ? "시험 때 최종 코드" : "";
  L.push(`${h} ${retry ? "시험 뒤 다시 풀기 과정 (시간 제한 없음)" : "풀이 과정 (시간순)"}`);
  if (!retry && p.runCount > runs.length) L.push("", `(코드 실행 ${p.runCount - runs.length}회는 코드를 저장하기 전 버전에서 해서 횟수만 남아 있습니다.)`);
  if (!events.length) L.push("", "코드 실행·제출 기록이 없습니다.");

  const printed = new Map<string, string>(); // 전체를 이미 적은 코드 → 적은 곳
  let prev: { code: string; name: string } | null = null;
  if (retry) {
    printed.set(p.starter.trimEnd(), base);
    prev = { code: p.starter, name: base };
  }
  const full = (code: string, name: string, title: string) => {
    const seen = printed.get(code.trimEnd());
    if (seen) {
      L.push("", `${title}: '${seen}'의 코드와 같음`);
    } else {
      L.push("", `${title}:`, ...fence("cpp", code));
      printed.set(code.trimEnd(), name);
    }
  };

  for (const ev of events) {
    let when: string;
    if (retry) when = fmtDateTime(ev.at);
    else {
      const at = Math.min(ev.at, e.endedAt ?? ev.at); // 종료 때 자동 제출은 채점이 끝난 시각이라 종료 시각으로 맞춘다
      const viewed = viewedMs(e, p.id, at);
      const since = viewed ?? (p.firstOpenedAt ? at - p.firstOpenedAt - pausedWithin(e, p.firstOpenedAt, at) : null);
      when = `시험 시작 후 ${fmtDuration(at - e.startedAt - pausedWithin(e, e.startedAt, at))}`;
      if (since !== null) when += viewed !== null ? `, 이 문제에 쓴 시간 ${fmtDuration(since)}` : `, 문제를 연 뒤 ${fmtDuration(since)}`;
    }
    L.push("", `**${ev.name}** — ${ev.head} [${when}]`);
    if (ev.lines.length) L.push("", ...ev.lines);

    let wroteFull = false;
    if (prev) {
      const d = diffCode(prev.code, ev.code);
      if (d.same) L.push("", `코드는 직전 기록(${prev.name})과 같음`);
      else if (d.text && d.added + d.removed <= ev.code.trimEnd().split("\n").length)
        L.push("", `직전 기록(${prev.name})에서 바뀐 부분 (+${d.added}줄, -${d.removed}줄):`, ...fence("diff", d.text));
      else {
        full(ev.code, ev.name, "코드를 대부분 새로 씀. 전체 코드"); // 바뀐 줄이 더 많으면 전체가 읽기 쉽다
        wroteFull = true;
      }
    }
    if (!wroteFull && (!prev || ev.submit)) full(ev.code, ev.name, ev.submit ? "제출한 코드 전체" : "처음 실행한 코드 전체");
    prev = { code: ev.code, name: ev.name };
  }

  if (!retry) {
    const code = p.submissions.at(-1)?.code ?? p.code;
    L.push("", `${h} 최종 코드`);
    if (code.trimEnd() === p.starter.trimEnd()) L.push("", "초기 코드 그대로 (작성한 코드 없음)");
    else if (printed.has(code.trimEnd())) L.push("", `위 '${printed.get(code.trimEnd())}'의 코드가 최종 코드입니다.`);
    else L.push(...fence("cpp", code));
  }
  return L;
}

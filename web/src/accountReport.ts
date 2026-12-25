// 계정(닉네임) 단위 코치용 종합 리포트: 끝난 시험 전체를 모아 습관·약점을 볼 수 있게 집계한다.
import { fmtDateTime, fmtDuration, fmtScore, VERDICT_LABEL } from "./format";
import { pausedWithin, processLines, viewedMs, visitFlow } from "./process";
import { examTotals, problemReport, type ProblemReport } from "./report";
import type { Exam, ProblemRecord, Verdict } from "./types";

export interface CoachData {
  nickname: string;
  exams: Exam[];
  retries: Exam[];
  tags: Record<string, string[]>;
  syncError: string;
  failed: string[];
}

interface Row {
  exam: Exam;
  no: number; // 세트 안 문제 번호 (1부터)
  rec: ProblemRecord;
  r: ProblemReport;
  tags: string[];
  pct: number; // 점수 백분율
  retry?: { best: number; count: number };
  retryExam?: Exam; // 이 문제를 다시 풀어 본 기록이 있는 '다시 풀기' 세션
  retryRec?: ProblemRecord;
}

const clip = (s: string | undefined, n: number) => {
  if (!s) return "";
  const one = s.replace(/\s*\n\s*/g, " ⏎ ");
  return one.length > n ? `${one.slice(0, n)} …(생략)` : one;
};
const avg = (xs: number[]) => (xs.length ? xs.reduce((a, b) => a + b, 0) / xs.length : 0);
const pct = (x: number) => `${Math.round(x)}%`;
const date = (t: number) => fmtDateTime(t).slice(0, 10);

/** 신호 이름만 뽑기: "신호 11: SIGSEGV (…)" → "SIGSEGV" */
function rteKind(detail?: string): string {
  const m = /(SIG[A-Z]+)/.exec(detail ?? "");
  if (m) return m[1];
  if (/종료 코드/.test(detail ?? "")) return "비정상 종료 코드";
  if (/반환하기 전에/.test(detail ?? "")) return "solution 반환 전 종료";
  return "기타";
}

function warningFlags(text: string): string[] {
  return [...new Set([...text.matchAll(/\[-W([\w-]+)(?:=[^\]]*)?\]/g)].map((m) => `-W${m[1]}`))];
}

function rowsOf(d: CoachData): Row[] {
  const retryByOrig = new Map(d.retries.map((e) => [e.retryOf!, e]));
  const rows: Row[] = [];
  for (const exam of d.exams) {
    const retry = retryByOrig.get(exam.id);
    exam.problems.forEach((rec, i) => {
      const r = problemReport(rec, exam);
      const rp = retry?.problems.find((p) => p.id === rec.id);
      const rs = rp?.submissions ?? [];
      rows.push({
        exam,
        no: i + 1,
        rec,
        r,
        tags: d.tags[`${exam.setId}/${rec.id}`] ?? [],
        pct: rec.maxScore ? (r.score / rec.maxScore) * 100 : 0,
        retry: rs.length ? { best: Math.max(...rs.map((s) => s.score ?? 0)), count: rs.length } : undefined,
        ...(retry && rp && (rs.length || rp.runs?.length) ? { retryExam: retry, retryRec: rp } : {}),
      });
    });
  }
  return rows;
}

export function accountMarkdown(d: CoachData): string {
  const L: string[] = [];
  const exams = d.exams;
  const rows = rowsOf(d);
  const totals = exams.map((e) => ({ e, t: examTotals(e) }));
  const examPct = (x: { t: ReturnType<typeof examTotals> }) => (x.t.max ? (x.t.score / x.t.max) * 100 : 0);

  L.push(`# 모의 코딩테스트 종합 리포트 — ${d.nickname || "(닉네임 없음)"}`);
  L.push("");
  L.push(
    "> 아래는 제가 C++로 본 모의 코딩테스트(카카오모빌리티 대비) 기록 전체입니다. 문제마다 '풀이 과정'에 코드 실행·제출할 때마다의 코드, 결과, 걸린 시간을 시간순으로 넣었습니다. " +
      "점수·실패 원인·풀이 습관 지표와 함께 이 과정을 따라가며 ① 제 사고 흐름(문제를 어떻게 이해하고 접근하는지, 어디서 막히는지, 틀렸을 때 어떻게 고치는지)에서 반복되는 패턴 " +
      "② 반복되는 코드 습관(좋은 점과 고칠 점) ③ 약한 알고리즘 유형과 자주 하는 실수 ④ 다음 2주 동안 무엇을 어떻게 연습하면 좋을지 구체적으로 조언해 주세요.",
  );
  L.push("");
  if (!exams.length) {
    L.push("아직 끝난 시험이 없습니다.");
    return L.join("\n") + "\n";
  }

  // ---------- 요약 ----------
  const real = totals.filter((x) => x.e.mode === "real");
  const solvedFull = rows.filter((r) => r.r.final && r.pct >= 100).length;
  const zero = rows.filter((r) => r.r.final && r.pct === 0).length;
  const noSubmit = rows.filter((r) => !r.r.final).length;
  L.push("## 요약");
  L.push("");
  L.push(`- 기간: ${date(exams[0].startedAt)} ~ ${date(exams.at(-1)!.endedAt ?? exams.at(-1)!.startedAt)}, 시험 ${exams.length}회 (실전 ${real.length}회, 연습 ${exams.length - real.length}회)`);
  L.push(`- 평균 점수: ${pct(avg(totals.map(examPct)))}${real.length ? ` (실전만 ${pct(avg(real.map(examPct)))})` : ""}`);
  if (totals.length >= 4) {
    const k = Math.min(3, Math.floor(totals.length / 2));
    L.push(`- 추세: 처음 ${k}회 평균 ${pct(avg(totals.slice(0, k).map(examPct)))} → 최근 ${k}회 평균 ${pct(avg(totals.slice(-k).map(examPct)))}`);
  }
  L.push(`- 문제 ${rows.length}개: 만점 ${solvedFull}, 부분 점수 ${rows.length - solvedFull - zero - noSubmit}, 0점 ${zero}, 제출 없음 ${noSubmit}`);
  L.push(`- 언어: C++ (g++), 메모리 제한 128MB`);
  L.push("- 실전 모드에서는 제출 결과를 시험이 끝날 때까지 볼 수 없고, 연습 모드에서는 제출할 때마다 점수와 케이스별 통과 여부를 볼 수 있습니다.");
  if (d.failed.length) L.push(`- (클라우드에서 불러오지 못한 시험 ${d.failed.length}회는 빠져 있습니다)`);
  L.push("");

  // ---------- 시험별 추이 ----------
  L.push("## 시험별 점수 추이");
  L.push("");
  L.push("| # | 일시 | 세트 | 모드 | 점수 | 사용 시간 / 제한 | 비고 |");
  L.push("|---|---|---|---|---|---|---|");
  totals.forEach(({ e, t }, i) => {
    const notes = [e.endReason === "timeout" ? "시간 종료" : "", (e.pauses ?? []).length ? `일시정지 ${(e.pauses ?? []).length}회` : ""].filter(Boolean).join(", ");
    L.push(
      `| ${i + 1} | ${fmtDateTime(e.startedAt)} | ${e.setName} | ${e.mode === "real" ? "실전" : "연습"} | ${fmtScore(t.score)} / ${fmtScore(t.max)} (${pct(examPct({ t }))}) | ${fmtDuration(t.usedMs)} / ${fmtDuration(e.durationMs)} | ${notes || "-"} |`,
    );
  });
  L.push("");

  const flows = exams.map((e, i) => ({ i, flow: visitFlow(e) })).filter((x) => x.flow);
  if (flows.length) {
    L.push("문제를 오간 순서(머문 시간):");
    L.push("");
    for (const { i, flow } of flows) L.push(`- 시험 #${i + 1}: ${flow}`);
    L.push("");
  }

  // ---------- 유형별 ----------
  const byTag = new Map<string, Row[]>();
  for (const r of rows) for (const t of r.tags) byTag.set(t, [...(byTag.get(t) ?? []), r]);
  if (byTag.size) {
    L.push("## 유형별 결과 (평균 점수가 낮은 순)");
    L.push("");
    L.push("| 유형 | 문제 수 | 평균 점수 | 만점 | 다시 풀기 후 만점 |");
    L.push("|---|---|---|---|---|");
    [...byTag.entries()]
      .map(([tag, rs]) => ({ tag, rs, a: avg(rs.map((r) => r.pct)) }))
      .sort((x, y) => x.a - y.a)
      .forEach(({ tag, rs, a }) => {
        const full = rs.filter((r) => r.pct >= 100).length;
        const fixed = rs.filter((r) => r.pct < 100 && r.retry && r.retry.best >= r.rec.maxScore).length;
        L.push(`| ${tag} | ${rs.length} | ${pct(a)} | ${full} | ${fixed} |`);
      });
    L.push("");
    L.push("(한 문제에 유형이 여러 개면 각 유형에 모두 셉니다. 제출하지 않은 문제도 0점으로 포함합니다.)");
    L.push("");
  }

  // ---------- 문제 번호별 ----------
  const byNo = new Map<number, Row[]>();
  for (const r of rows) byNo.set(r.no, [...(byNo.get(r.no) ?? []), r]);
  L.push("## 문제 번호별 (세트 안 순서: 1번 쉬움 → 3번 어려움)");
  L.push("");
  L.push("| 번호 | 문제 수 | 평균 점수 | 평균 걸린 시간 |");
  L.push("|---|---|---|---|");
  [...byNo.entries()]
    .sort((a, b) => a[0] - b[0])
    .forEach(([no, rs]) => {
      const times = rs.map((r) => r.r.elapsedMs).filter((x): x is number => x !== null);
      L.push(`| ${no}번 | ${rs.length} | ${pct(avg(rs.map((r) => r.pct)))} | ${times.length ? fmtDuration(avg(times)) : "-"} |`);
    });
  L.push("");

  // ---------- 실패 원인 ----------
  const verdicts = new Map<Verdict, number>();
  const rtes = new Map<string, number>();
  let compileErr = 0;
  for (const r of rows) {
    const f = r.r.final;
    if (!f) continue;
    if (f.compile && !f.compile.ok) { compileErr++; continue; }
    for (const c of f.cases ?? []) {
      if (c.verdict === "pass") continue;
      verdicts.set(c.verdict, (verdicts.get(c.verdict) ?? 0) + 1);
      if (c.verdict === "rte") rtes.set(rteKind(c.detail), (rtes.get(rteKind(c.detail)) ?? 0) + 1);
    }
  }
  const warn = new Map<string, number>();
  for (const r of rows) for (const w of warningFlags(r.r.warnings)) warn.set(w, (warn.get(w) ?? 0) + 1);
  L.push("## 실패 원인 (각 문제의 최종 제출 기준, 숨은 케이스 수)");
  L.push("");
  if (!verdicts.size && !compileErr) L.push("- 실패한 케이스가 없습니다.");
  for (const [v, n] of [...verdicts.entries()].sort((a, b) => b[1] - a[1])) {
    const extra = v === "rte" && rtes.size ? ` (${[...rtes.entries()].map(([k, x]) => `${k} ${x}`).join(", ")})` : "";
    L.push(`- ${VERDICT_LABEL[v]}: ${n}케이스${extra}`);
  }
  if (compileErr) L.push(`- 최종 제출이 컴파일 에러라 0점: ${compileErr}문제`);
  L.push(
    `- 컴파일 경고(-Wall)가 있었던 문제: ${warn.size ? [...warn.entries()].sort((a, b) => b[1] - a[1]).map(([w, n]) => `${w} ${n}문제`).join(", ") : "없음"}`,
  );
  L.push("");

  // ---------- 풀이 습관 ----------
  const submitted = rows.filter((r) => r.rec.submissions.length > 0);
  const firstSubmitMs = submitted
    .filter((r) => r.rec.firstOpenedAt)
    .map((r) => r.rec.submissions[0].at - r.rec.firstOpenedAt! - pausedWithin(r.exam, r.rec.firstOpenedAt!, r.rec.submissions[0].at));
  const noRun = submitted.filter((r) => r.rec.runCount === 0).length;
  const autoOnly = rows.filter((r) => r.rec.submissions.length > 0 && r.rec.submissions.every((s) => s.auto)).length;
  const dropped = rows.filter((r) => {
    const sc = r.rec.submissions.map((s) => s.score ?? 0);
    return sc.length >= 2 && sc[sc.length - 1] < Math.max(...sc.slice(0, -1));
  }).length;
  const improved = rows.filter((r) => {
    const sc = r.rec.submissions.map((s) => s.score ?? 0);
    return sc.length >= 2 && sc[sc.length - 1] > sc[0];
  }).length;
  const timeRatio = avg(totals.map(({ e, t }) => (e.durationMs ? (t.usedMs / e.durationMs) * 100 : 0)));
  L.push("## 풀이 습관 지표");
  L.push("");
  L.push(`- 문제당 평균 코드 실행 ${avg(rows.map((r) => r.rec.runCount)).toFixed(1)}회, 평균 제출 ${avg(rows.map((r) => r.rec.submissions.length)).toFixed(1)}회`);
  L.push(`- 코드 실행(입출력 예 확인) 없이 바로 제출한 문제: ${noRun}개 / 제출한 ${submitted.length}개`);
  L.push(`- 직접 제출하지 않아 시험 종료 때 자동 제출된 문제: ${autoOnly}개`);
  L.push(`- 처음 연 뒤 첫 제출까지 평균: ${firstSubmitMs.length ? fmtDuration(avg(firstSubmitMs)) : "-"}`);
  L.push(`- 여러 번 제출해 점수가 오른 문제 ${improved}개, 마지막 제출이 이전 최고점보다 낮은 문제 ${dropped}개 (실전은 마지막 제출이 최종)`);
  L.push(`- 시험 시간 사용률 평균 ${pct(timeRatio)}, 시간 종료로 끝난 시험 ${exams.filter((e) => e.endReason === "timeout").length}회`);
  L.push("");

  // ---------- 문제별 ----------
  L.push("## 문제별 기록 (최근 시험부터)");
  for (const row of [...rows].reverse()) {
    const { exam, rec, r } = row;
    L.push("");
    L.push(
      `### ${exam.setName} ${row.no}번. ${rec.title} — ${fmtScore(r.score)} / ${fmtScore(rec.maxScore)} (${date(exam.startedAt)}, ${exam.mode === "real" ? "실전" : "연습"})`,
    );
    L.push("");
    if (row.tags.length) L.push(`- 유형: ${row.tags.join(", ")}`);
    const flow = rec.submissions.map((s) => (s.compile && !s.compile.ok ? "컴파일 에러" : fmtScore(s.score ?? 0)) + (s.auto ? "(자동)" : "")).join(" → ");
    const viewed = viewedMs(exam, rec.id);
    L.push(`- 걸린 시간 ${r.elapsedMs === null ? "-" : fmtDuration(r.elapsedMs)}${viewed !== null ? ` (화면에 띄워 둔 시간 ${fmtDuration(viewed)})` : ""}, 코드 실행 ${rec.runCount}회, 제출 ${rec.submissions.length}회${flow ? ` (점수 흐름: ${flow})` : ""}`);
    if (r.final?.compile && !r.final.compile.ok) {
      L.push(`- 최종 제출 컴파일 에러: \`${clip(r.final.compile.message, 300)}\``);
    } else if (r.failed.length) {
      const kinds = new Map<string, number>();
      for (const { c } of r.failed) kinds.set(VERDICT_LABEL[c.verdict], (kinds.get(VERDICT_LABEL[c.verdict]) ?? 0) + 1);
      L.push(`- 실패한 숨은 케이스 ${r.failed.length}개: ${[...kinds.entries()].map(([k, n]) => `${k} ${n}`).join(", ")}`);
      for (const { n, c } of r.failed.slice(0, 2)) {
        L.push(`  - 테스트 ${n}: 입력 \`${clip(String(c.input ?? ""), 160)}\` / 기댓값 \`${clip(c.expected, 80)}\` / 내 출력 \`${c.actual !== undefined ? clip(c.actual, 80) : "-"}\`${c.detail ? ` / ${c.detail}` : ""}`);
      }
    }
    const flags = warningFlags(r.warnings);
    if (flags.length) L.push(`- 컴파일 경고: ${flags.join(", ")}`);
    if (row.retry) L.push(`- 다시 풀기: 제출 ${row.retry.count}회, 최고 ${fmtScore(row.retry.best)}점`);
    if (row.pct < 100) {
      L.push("");
      L.push("지문:");
      L.push("");
      L.push(
        rec.statement
          .trim()
          .split("\n")
          .map((l) => `> ${l}`)
          .join("\n"),
      );
    }
    L.push("");
    L.push(...processLines(exam, rec, "####"));
    if (row.retryExam && row.retryRec) L.push("", ...processLines(row.retryExam, row.retryRec, "####"));
  }
  return L.join("\n") + "\n";
}

export async function copyText(text: string) {
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    // 클립보드 API를 쓸 수 없는 환경 대비
    const ta = document.createElement("textarea");
    ta.value = text;
    document.body.appendChild(ta);
    ta.select();
    document.execCommand("copy");
    ta.remove();
  }
}

export function downloadText(filename: string, text: string) {
  const blob = new Blob([text], { type: "text/markdown;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = filename;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

// 리포트 계산과 코치용 마크다운
import { fmtDateTime, fmtDuration, fmtMs, fmtScore, fmtTime, VERDICT_LABEL } from "./format";
import { hasProcess, pausedWithin, processLines, viewedMs, visitFlow } from "./process";
import type { CaseResult, Exam, ProblemRecord, Submission } from "./types";

export interface ProblemReport {
  rec: ProblemRecord;
  final: Submission | undefined;
  score: number;
  // 이 문제를 화면에 띄워 두고 푼 시간의 합 (다른 문제를 본 시간과 일시정지 제외). 문제들의 합 = 사용 시간
  elapsedMs: number | null;
  // 문제를 오간 기록이 없는 예전 시험: 처음 연 시각 → 마지막 제출. 다른 문제를 푼 시간도 들어 있어 '최대' 값이다
  elapsedMaxMs: number | null;
  failed: { n: number; c: CaseResult }[]; // n: 테스트 번호(1부터)
  warnings: string;
}

export function pauseSummary(e: Exam): string {
  const n = (e.pauses ?? []).length;
  return n ? `일시정지 ${n}회(총 ${fmtDuration(e.pausedMs ?? pausedWithin(e, e.startedAt, e.endedAt ?? Date.now()))})` : "";
}

/** "52분 26초". 예전 시험이라 정확히 알 수 없으면 "최대 2시간 14분" */
export function fmtElapsed(r: ProblemReport): string {
  if (r.elapsedMs !== null) return r.elapsedMs > 0 ? fmtDuration(r.elapsedMs) : "-";
  return r.elapsedMaxMs !== null ? `최대 ${fmtDuration(r.elapsedMaxMs)}` : "-";
}

export function problemReport(p: ProblemRecord, e: Exam): ProblemReport {
  const final = p.submissions.at(-1);
  // 브라우저를 닫아 둔 채 시간이 끝나면 자동 제출은 나중에 다시 열었을 때 기록되므로, 시험이 끝난 시각까지만 센다
  const finalAt = final && Math.min(final.at, e.endedAt ?? final.at);
  const failed = (final?.cases ?? []).map((c, i) => ({ n: i + 1, c })).filter((x) => x.c.verdict !== "pass");
  return {
    rec: p,
    final,
    score: final?.score ?? 0,
    elapsedMs: viewedMs(e, p.id),
    elapsedMaxMs: p.firstOpenedAt && finalAt ? finalAt - p.firstOpenedAt - pausedWithin(e, p.firstOpenedAt, finalAt) : null,
    failed,
    warnings: (final?.compile?.ok ? final.compile.warnings : p.lastRunWarnings) || "",
  };
}

export function examTotals(e: Exam) {
  const reports = e.problems.map((p) => problemReport(p, e));
  return {
    reports,
    score: reports.reduce((a, r) => a + r.score, 0),
    max: e.problems.reduce((a, p) => a + p.maxScore, 0),
    usedMs: (e.endedAt ?? Date.now()) - e.startedAt - pausedWithin(e, e.startedAt, e.endedAt ?? Date.now()),
  };
}

const clip = (s: string | undefined, n = 300) => {
  if (!s) return "";
  return s.length > n ? `${s.slice(0, n)} …(${s.length - n}자 생략)` : s;
};

/** 코치용 마크다운. retry: 이 시험의 '다시 풀기' 세션 (있으면 그 과정도 넣는다) */
export function toMarkdown(e: Exam, retry: Exam | null = null): string {
  const t = examTotals(e);
  const L: string[] = [];
  L.push(`# 모의 코딩테스트 리포트 — ${e.setName}`);
  L.push("");
  L.push(
    "> 아래는 제가 C++로 본 모의 코딩테스트 기록입니다. 문제마다 '풀이 과정'에 코드 실행·제출할 때마다의 코드와 결과, 그 사이에 쓰다 멈추거나 지운 중간 코드를 걸린 시간과 함께 시간순으로 넣었습니다. " +
      "이 과정을 따라가며 ① 제가 문제를 어떻게 이해하고 접근했는지 ② 어디서 막히거나 잘못 짚었고 그때 무엇을 확인했어야 하는지 ③ 고치는 방식(디버깅 습관)과 시간 배분에서 바꿀 점을 조언해 주세요.",
  );
  L.push("");
  L.push(`- 모드: ${e.mode === "real" ? "실전" : "연습"}`);
  L.push(
    `- 일시: ${fmtDateTime(e.startedAt)} ~ ${e.endedAt ? fmtTime(e.endedAt) : "진행 중"} (사용 ${fmtDuration(t.usedMs)} / 제한 ${fmtDuration(e.durationMs)}${e.endReason === "timeout" ? ", 시간 종료" : ""}${pauseSummary(e) ? `, ${pauseSummary(e)} — 사용 시간에서 제외` : ""})`,
  );
  L.push(`- 총점: **${fmtScore(t.score)} / ${fmtScore(t.max)}**`);
  L.push(`- 언어: C++ (g++ ${e.flags})`);
  if (visitFlow(e)) L.push(`- 문제를 오간 순서(머문 시간): ${visitFlow(e)}`);
  if (e.handoffs?.length)
    L.push(`- 다른 기기로 옮겨 이어서 풂: ${e.handoffs.map((h) => `시험 시작 후 ${fmtDuration(h - e.startedAt - pausedWithin(e, e.startedAt, h))}`).join(", ")}`);
  L.push(
    e.mode === "real"
      ? "- 실전 모드라 제출 결과(점수·통과 수)는 시험이 끝날 때까지 볼 수 없었습니다. 코드 실행 결과(입출력 예·추가한 테스트)만 보면서 풀었습니다."
      : "- 연습 모드라 제출할 때마다 점수와 케이스별 통과 여부를 봤습니다. 숨은 케이스의 입력·기댓값은 시험이 끝날 때까지 볼 수 없었습니다.",
  );
  L.push("");
  L.push("| 문제 | 점수 | 걸린 시간 | 코드 실행 | 제출 |");
  L.push("|---|---|---|---|---|");
  t.reports.forEach((r, i) => {
    L.push(
      `| ${i + 1}. ${r.rec.title} | ${fmtScore(r.score)} / ${fmtScore(r.rec.maxScore)} | ${fmtElapsed(r)} | ${r.rec.runCount}회 | ${r.rec.submissions.length}회 |`,
    );
  });

  t.reports.forEach((r, i) => {
    const p = r.rec;
    L.push("");
    L.push(`## 문제 ${i + 1}. ${p.title} — ${fmtScore(r.score)} / ${fmtScore(p.maxScore)}`);
    L.push("");
    L.push(`- 처음 연 시각: ${p.firstOpenedAt ? fmtTime(p.firstOpenedAt) : "열지 않음"}`);
    L.push(
      r.elapsedMs !== null
        ? `- 걸린 시간(이 문제를 띄워 두고 푼 시간의 합, 다른 문제·일시정지 제외): ${fmtElapsed(r)}`
        : `- 걸린 시간(처음 연 시각 → 마지막 제출, 그 사이 다른 문제를 푼 시간도 포함): ${fmtElapsed(r)}`,
    );
    L.push(`- 코드 실행 ${p.runCount}회, 제출 ${p.submissions.length}회`);
    L.push("");
    L.push("### 문제 지문");
    L.push("");
    L.push(
      p.statement
        .trim()
        .split("\n")
        .map((l) => `> ${l}`)
        .join("\n"),
    );
    L.push("");
    L.push(...processLines(e, p, "###"));
    L.push("");
    if (r.final?.compile && !r.final.compile.ok) {
      L.push("### 최종 제출: 컴파일 에러");
      L.push("```");
      L.push(clip(r.final.compile.message, 3000));
      L.push("```");
    } else if (r.final) {
      L.push(`### 최종 제출에서 실패한 숨은 케이스 (${r.failed.length}개)`);
      if (!r.failed.length) L.push("", "없음 — 모든 숨은 케이스 통과");
      for (const { n, c } of r.failed) {
        L.push("");
        L.push(`- **테스트 ${n} — ${VERDICT_LABEL[c.verdict]}**${c.timeMs !== null ? ` (${fmtMs(c.timeMs)})` : ""}`);
        L.push(`  - 입력: \`${clip(String(c.input ?? ""))}\``);
        L.push(`  - 기댓값: \`${clip(c.expected)}\``);
        L.push(`  - 내 출력: \`${c.actual !== undefined ? clip(c.actual) : "-"}\``);
        if (c.detail) L.push(`  - 상세: ${c.detail}`);
        if (c.stderr?.trim()) L.push(`  - stderr: \`${clip(c.stderr.trim().replace(/\n/g, " ⏎ "), 300)}\``);
      }
    } else {
      L.push("### 제출 없음");
    }
    L.push("");
    L.push("### 컴파일 경고 (-Wall)");
    if (r.warnings.trim()) {
      L.push("```");
      L.push(clip(r.warnings.trim(), 3000));
      L.push("```");
    } else {
      L.push("", "없음");
    }
    const rp = retry?.problems.find((x) => x.id === p.id);
    if (retry && rp && hasProcess(rp)) L.push("", ...processLines(retry, rp, "###"));
  });
  return L.join("\n") + "\n";
}

export function downloadMarkdown(e: Exam, retry: Exam | null = null) {
  const blob = new Blob([toMarkdown(e, retry)], { type: "text/markdown;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `report-${e.setId}-${e.id}.md`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

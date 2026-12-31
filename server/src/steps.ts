// 중간 기록: 코드 실행·제출을 하지 않아도 풀이 과정이 남도록, 의미 있는 순간의 코드를 자동으로 남긴다.
// 코드가 바뀔 때(자동 저장) '바뀌기 직전의 코드'를 아래 경우에 남긴다. 시험 화면에는 아무것도 표시하지 않는다.
//  - 여러 줄을 지우거나 갈아엎음 (버린 접근)
//  - 한동안 멈췄다가 다시 쓰기 시작함 (생각한 지점)
//  - 마지막 기록 뒤로 오래 계속 씀
import type { ProblemRecord } from "./exams.ts";

export interface StepRecord {
  at: number; // 이 코드가 된 시각
  until: number; // 다음에 코드가 바뀐 시각 (until - at: 이 상태로 멈춰 있던 시간)
  code: string;
}

const THINK_MS = 30_000; // 이만큼 멈추면 생각한 지점으로 본다
const GAP_MS = 60_000; // 생각한 지점은 마지막 기록에서 이만큼은 지나야 남긴다
const LONG_MS = 180_000; // 멈추지 않고 계속 써도 이만큼마다 남긴다
const CUT_LINES = 3; // 이만큼 줄이 없어지면 버린 접근으로 본다
const MAX_STEPS = 300; // 문제마다

/** 들여쓰기·빈 줄·괄호만 있는 줄을 뺀 내용 */
const linesOf = (code: string) =>
  code
    .split("\n")
    .map((l) => l.trim())
    .filter((l) => l && !/^[{}();]+$/.test(l));

function dropped(from: string[], to: string[]): number {
  const left = new Map<string, number>();
  for (const l of to) left.set(l, (left.get(l) ?? 0) + 1);
  let n = 0;
  for (const l of from) {
    const c = left.get(l) ?? 0;
    if (c) left.set(l, c - 1);
    else n++;
  }
  return n;
}

/** r.code가 next로 바뀌기 직전에 부른다. openedAt: 이 문제의 첫 기록 전 기준 시각 */
export function noteStep(r: ProblemRecord, next: string, now: number, openedAt: number) {
  const steps = r.steps ?? [];
  if (steps.length >= MAX_STEPS) return;
  let last = { at: openedAt, code: r.starter };
  for (const x of [steps.at(-1), r.runs?.at(-1), r.submissions.at(-1)]) if (x && x.at >= last.at) last = x;
  const cur = linesOf(r.code);
  if (cur.join("\n") === linesOf(last.code).join("\n")) return; // 이미 남긴 코드

  const at = Math.min(r.changedAt ?? r.codeSavedAt, now);
  const gone = now - last.at;
  const slow = 1 + Math.floor(steps.length / 50); // 기록이 많아지면 드문드문
  const cut = dropped(cur, linesOf(next)) >= CUT_LINES;
  const thought = now - at >= THINK_MS && gone >= GAP_MS * slow;
  if (cut || thought || gone >= LONG_MS * slow) r.steps = [...steps, { at, until: now, code: r.code }];
}

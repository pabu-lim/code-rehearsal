// 문제 파일 검사
//   node scripts/check-problems.ts            모든 세트 형식 검사 + 모범 답안(solution.cpp)으로 정답 검증
//   node scripts/check-problems.ts <세트id>   해당 세트만
import fs from "node:fs";
import path from "node:path";
import { config } from "../server/src/config.ts";
import { initEngine, judge } from "../server/src/judge/engine.ts";
import { listSetIds, loadSet } from "../server/src/problems.ts";

const only = process.argv[2];
let bad = 0;
let engineReady = false;

for (const id of listSetIds()) {
  if (only && id !== only) continue;
  let set;
  try {
    set = loadSet(id);
  } catch (e) {
    bad++;
    console.log(`✘ ${id}: ${(e as Error).message}`);
    continue;
  }
  console.log(`■ ${id} — ${set.name} (${set.problems.length}문제, ${set.timeLimitMin}분)`);
  for (const p of set.problems) {
    const head = `  - ${p.id} "${p.title}" ${p.score}점, 예 ${p.examples.length}개, 숨은 ${p.hidden.length}개`;
    if (p.hidden.length === 0) {
      bad++;
      console.log(`${head}\n    ✘ 숨은 케이스(hidden)가 없습니다`);
      continue;
    }
    const sol = path.join(config.problemsDir, id, p.id, "solution.cpp");
    if (!fs.existsSync(sol)) {
      console.log(`${head}\n    · 모범 답안(solution.cpp)이 없어 정답 검증은 건너뜀`);
      continue;
    }
    if (!engineReady) {
      initEngine();
      engineReady = true;
    }
    const r = await judge({
      code: fs.readFileSync(sol, "utf8"),
      signature: p.signature,
      cases: [...p.examples, ...p.hidden],
      timeLimitMs: p.timeLimitSec * 1000,
      memoryLimitMb: p.memoryLimitMb,
    });
    if (!r.compile.ok) {
      bad++;
      console.log(`${head}\n    ✘ 모범 답안 컴파일 에러:\n${r.compile.message}`);
      continue;
    }
    const wrong = r.results
      .map((c, i) => ({ c, i }))
      .filter((x) => x.c.verdict !== "pass");
    if (wrong.length) {
      bad++;
      console.log(`${head}\n    ✘ 모범 답안과 다른 케이스 ${wrong.length}개:`);
      for (const { c, i } of wrong.slice(0, 10)) {
        const where = i < p.examples.length ? `examples[${i}]` : `hidden[${i - p.examples.length}]`;
        console.log(`      ${where}: ${c.verdict} 기댓값 ${c.expected} / 모범 답안 ${c.actual ?? c.detail}`);
      }
    } else {
      const slowest = Math.max(...r.results.map((c) => c.timeMs ?? 0));
      console.log(`${head}\n    ✔ 모범 답안이 모든 케이스 통과 (가장 느린 케이스 ${slowest.toFixed(2)}ms)`);
    }
  }
}
console.log(bad ? `\n✘ 문제 ${bad}건` : "\n✔ 이상 없음");
process.exit(bad ? 1 : 0);

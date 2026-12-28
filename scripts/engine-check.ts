// 1단계 확인용: 채점 엔진에 여러 종류의 코드를 넣어 보고 판정을 출력·검증한다.
//   node scripts/engine-check.ts            (전체, 시간 초과 케이스는 문제 제한 10초 그대로)
//   node scripts/engine-check.ts --quick    (시간 초과 케이스를 2초 제한으로)
import { execSync } from "node:child_process";
import { initEngine, judge, ensurePch, parseFlags, type CaseResult, type JudgeResult } from "../server/src/judge/engine.ts";
import { loadSet } from "../server/src/problems.ts";

const quick = process.argv.includes("--quick");
initEngine();
await ensurePch(parseFlags(undefined));

const set = loadSet("sample");
const robot = set.problems.find((p) => p.id === "delivery-robot")!;
const avg = set.problems.find((p) => p.id === "top-k-average")!;

const HEAD = "#include <bits/stdc++.h>\nusing namespace std;\n\n";
const label: Record<string, string> = {
  pass: "통과",
  fail: "실패",
  tle: "실패 (시간 초과)",
  mle: "실패 (메모리 초과)",
  rte: "실패 (런타임 에러)",
  input_error: "실패 (입력 형식 오류)",
  error: "채점기 오류",
};

function show(r: JudgeResult) {
  if (!r.compile.ok) {
    console.log("  컴파일 에러:\n" + r.compile.message.replace(/^/gm, "    "));
    return;
  }
  r.results.forEach((c: CaseResult, i) => {
    const t = c.timeMs === null ? "" : ` (${c.timeMs.toFixed(2)}ms, ${c.memMb.toFixed(2)}MB)`;
    console.log(`  테스트 ${i + 1} 〉 ${label[c.verdict]}${t}`);
    if (c.verdict === "fail") console.log(`      기댓값 〉 ${c.expected}\n      실행 결과 〉 ${c.actual}`);
    if (c.detail) console.log(`      ${c.detail}`);
    if (c.stdout) console.log(`      출력 〉 ${c.stdout.slice(0, 120).replace(/\n/g, "⏎")}`);
    if (c.verdict !== "pass" && c.stderr) console.log(`      stderr 〉 ${c.stderr.trim().slice(0, 200).replace(/\n/g, "⏎")}`);
  });
  if (r.compile.warnings) console.log("  [리포트용 경고]\n" + r.compile.warnings.replace(/^/gm, "    "));
}

let failures = 0;
async function scenario(
  title: string,
  code: string,
  expect: (r: JudgeResult) => boolean,
  opts: { problem?: typeof robot; hidden?: boolean; timeLimitMs?: number } = {},
) {
  const p = opts.problem ?? robot;
  const cases = opts.hidden ? p.hidden : p.examples;
  const t0 = Date.now();
  const r = await judge({ code, signature: p.signature, cases, timeLimitMs: opts.timeLimitMs ?? p.timeLimitSec * 1000 });
  const ok = expect(r);
  if (!ok) failures++;
  console.log(`\n■ ${title}  [${p.title}, ${cases.length}케이스, 컴파일 ${r.compile.ms}ms, 전체 ${Date.now() - t0}ms] ${ok ? "✔ 예상대로" : "✘ 예상과 다름"}`);
  show(r);
  return r;
}
const all = (v: string) => (r: JudgeResult) => r.compile.ok && r.results.every((c) => c.verdict === v);

const correctRobot = (await import("node:fs")).readFileSync("problems/sample/delivery-robot/solution.cpp", "utf8");
const correctAvg = (await import("node:fs")).readFileSync("problems/sample/top-k-average/solution.cpp", "utf8");

await scenario("정답 코드 (입출력 예)", correctRobot, all("pass"));
await scenario("정답 코드 (숨은 케이스 전체)", correctRobot, all("pass"), { hidden: true });
await scenario("정답 코드 (double 반환, 오차 1e-6)", correctAvg, all("pass"), { problem: avg, hidden: true });
await scenario(
  "오답 코드",
  HEAD + "int solution(vector<string> maps) {\n    return maps.size() + maps[0].size() - 2;\n}\n",
  (r) => r.results.some((c) => c.verdict === "fail"),
);

const limit = quick ? 2000 : undefined;
const tleStart = Date.now();
await scenario(
  `무한 루프 (제한 ${(limit ?? robot.timeLimitSec * 1000) / 1000}초)`,
  HEAD + "int solution(vector<string> maps) {\n    volatile long long x = 0;\n    while (true) x++;\n    return 0;\n}\n",
  all("tle"),
  { timeLimitMs: limit },
);
const leftover = execSync("ps -eo user:20,pid,etime,cmd | awk '$1==\"cr-sandbox\"' || true").toString().trim();
console.log(`  → 시간 초과 후 남은 샌드박스 프로세스: ${leftover ? "\n" + leftover : "없음 ✔"} (총 ${Date.now() - tleStart}ms)`);
if (leftover) failures++;

// 무한 루프를 제출해도 '케이스 수 × 제한 시간'만큼 걸리지 않아야 한다
const manyStart = Date.now();
const lim = limit ?? robot.timeLimitSec * 1000;
await scenario(
  "무한 루프 제출 (숨은 케이스 전체 → 제한 시간을 다 쓰는 케이스는 2개뿐)",
  HEAD + "int solution(vector<string> maps) {\n    volatile int x = 0;\n    while (true) x = x ^ 1;\n    return 0;\n}\n",
  (r) =>
    all("tle")(r) &&
    r.results.length === robot.hidden.length &&
    Date.now() - manyStart < 2 * lim + robot.hidden.length * 600 + r.compile.ms + 2000,
  { timeLimitMs: limit, hidden: true },
);

await scenario(
  "배열 범위 밖 접근 (operator[])",
  HEAD + "int solution(vector<string> maps) {\n    vector<int> v(10);\n    return v[100000000 + maps.size()];\n}\n",
  all("rte"),
);
await scenario(
  "배열 범위 밖 접근 (.at())",
  HEAD + "int solution(vector<string> maps) {\n    vector<int> v(10);\n    return v.at(100 + maps.size());\n}\n",
  all("rte"),
);
await scenario(
  "0으로 나누기",
  HEAD + "int solution(vector<string> maps) {\n    int zero = maps[0].find('Z') + 1;  // npos + 1 == 0\n    return 10 / zero;\n}\n",
  all("rte"),
);
await scenario(
  "깊은 재귀 (스택 오버플로)",
  HEAD + "int f(int n) { volatile int pad[64]; pad[0] = n; return n == 0 ? 0 : f(n - 1) + pad[0] % 2; }\nint solution(vector<string> maps) {\n    return f(100000000 + maps.size());\n}\n",
  all("rte"),
);
await scenario(
  "문법 오류",
  HEAD + "int solution(vector<string> maps) {\n    int answer = 0\n    return answer;\n}\n",
  (r) => !r.compile.ok && /solution\.cpp:6:5: error: expected/.test(r.compile.message),
);
await scenario(
  "return 누락",
  HEAD + "int solution(vector<string> maps) {\n    int answer = maps.size();\n    if (answer > 1000) return answer;\n}\n",
  (r) => r.compile.ok && /Wreturn-type/.test(r.compile.warnings),
);

// ---- 격리 확인 ----
await scenario(
  "보안: 네트워크·파일 쓰기·fork 시도 (모두 막혀야 함 → 결과 -3 기대)",
  "#include <bits/stdc++.h>\n#include <sys/socket.h>\n#include <unistd.h>\nusing namespace std;\n" +
    "int solution(vector<string> maps) {\n" +
    "    int blocked = 0;\n" +
    "    if (socket(AF_INET, SOCK_STREAM, 0) < 0) blocked--;\n" +
    "    if (fopen(\"/tmp/cr-escape.txt\", \"w\") == nullptr) blocked--;\n" +
    "    if (fork() < 0) blocked--;\n" +
    "    cout << \"blocked=\" << blocked << endl;\n" +
    "    return blocked;\n}\n",
  (r) => r.results.every((c) => c.actual === "-3"),
);
await scenario(
  "보안: 출력 폭주 (16MB 제한)",
  HEAD + "int solution(vector<string> maps) {\n    string s(1 << 20, 'x');\n    while (true) cout << s;\n}\n",
  all("rte"),
);
await scenario(
  "메모리 200MB 사용 (제한 128MB → 메모리 초과)",
  HEAD + "int solution(vector<string> maps) {\n    vector<int> v(50000000, 1);\n    return v[maps.size()] + (int)maps.size() * 0;\n}\n",
  all("mle"),
);
await scenario(
  "메모리 100MB 사용 (제한 128MB 안 → 메모리 초과 아님)",
  HEAD + "int solution(vector<string> maps) {\n    vector<int> v(25000000, 1);\n    return v[maps.size()] * 0 + 5;\n}\n",
  (r) => r.compile.ok && r.results.every((c) => c.verdict !== "mle" && c.verdict !== "rte"),
);
await scenario(
  "한 번에 2GB 할당 (할당 실패 → 메모리 초과)",
  HEAD + "int solution(vector<string> maps) {\n    vector<long long> v(250000000);\n    return v.size();\n}\n",
  all("mle"),
);

console.log(failures ? `\n✘ 예상과 다른 시나리오 ${failures}개` : "\n✔ 모든 시나리오가 예상대로 동작");
process.exit(failures ? 1 : 0);

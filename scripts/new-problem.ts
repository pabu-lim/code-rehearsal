// 새 문제 틀 만들기
//   node scripts/new-problem.ts <세트id> <문제id> "<제목>"
// 세트가 없으면 set.json도 만든다. 만든 뒤 problem.md / meta.json / tests.json / solution.cpp 를 채우고
//   node scripts/check-problems.ts <세트id>
// 로 검사한다.
import fs from "node:fs";
import path from "node:path";
import { config } from "../server/src/config.ts";

const [setId, pid, title] = process.argv.slice(2);
if (!setId || !pid || !/^[\w-]+$/.test(setId) || !/^[\w-]+$/.test(pid)) {
  console.log('사용법: node scripts/new-problem.ts <세트id> <문제id> "<제목>"   (id는 영문·숫자·-·_)');
  process.exit(1);
}
const setDir = path.join(config.problemsDir, setId);
const dir = path.join(setDir, pid);
if (fs.existsSync(dir)) {
  console.log(`이미 있습니다: ${dir}`);
  process.exit(1);
}
fs.mkdirSync(dir, { recursive: true });

const setFile = path.join(setDir, "set.json");
const set = fs.existsSync(setFile)
  ? JSON.parse(fs.readFileSync(setFile, "utf8"))
  : { name: setId, timeLimitMin: 90, problems: [] as string[] };
set.problems.push(pid);
fs.writeFileSync(setFile, JSON.stringify(set, null, 2) + "\n");

fs.writeFileSync(
  path.join(dir, "meta.json"),
  JSON.stringify(
    {
      title: title ?? pid,
      tags: ["구현"], // 유형 태그 (코치용 종합 리포트에서 유형별 점수로 집계, 시험 화면에는 안 보임)
      score: 100,
      timeLimitSec: 10,
      signature: {
        returnType: "int",
        name: "solution",
        params: [{ name: "numbers", type: "vector<int>" }],
      },
    },
    null,
    2,
  ) + "\n",
);
fs.writeFileSync(
  path.join(dir, "problem.md"),
  `## 문제 설명

(여기에 문제 설명)

## 제한사항

- 1 ≤ \`numbers\`의 길이 ≤ 100,000

## 입출력 예

| numbers | result |
|---|---|
| [1, 2, 3] | 6 |

## 입출력 예 설명

**입출력 예 #1**

- 설명
`,
);
fs.writeFileSync(
  path.join(dir, "tests.json"),
  JSON.stringify(
    {
      examples: [{ input: [[1, 2, 3]], output: 6 }],
      hidden: [
        { input: [[1, 2, 3]], output: 6 },
        { input: [[5]], output: 5 },
      ],
    },
    null,
    2,
  ) + "\n",
);
fs.writeFileSync(
  path.join(dir, "solution.cpp"),
  `#include <bits/stdc++.h>
using namespace std;

// 모범 답안: tests.json의 정답 검증에만 쓰이고 시험 화면에는 나오지 않습니다.
int solution(vector<int> numbers) {
    int answer = 0;
    for (int x : numbers) answer += x;
    return answer;
}
`,
);
console.log(`만들었습니다: ${dir}`);
console.log(`다음: 파일을 채운 뒤  node scripts/check-problems.ts ${setId}`);

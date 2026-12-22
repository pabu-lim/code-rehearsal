import random
from common import build

SET, PID = "mobility-2", "speeding-segments"

def fast(speeds, limit, t, g):
    runs, i, n = [], 0, len(speeds)
    while i < n:
        if speeds[i] > limit:
            j = i
            while j + 1 < n and speeds[j + 1] > limit: j += 1
            runs.append([i, j]); i = j + 1
        else:
            i += 1
    merged = []
    for s, e in runs:
        if merged and s - merged[-1][1] - 1 <= g: merged[-1][1] = e
        else: merged.append([s, e])
    return [seg for seg in merged if seg[1] - seg[0] + 1 >= t]

def brute(speeds, limit, t, g):
    n = len(speeds)
    mark = [v > limit for v in speeds]
    over = [v > limit for v in speeds]
    # 과속 초 사이의 비과속 구간(양쪽이 과속)을 길이가 g 이하면 채운다
    i = 0
    while i < n:
        if not over[i]:
            j = i
            while j < n and not over[j]: j += 1
            if i > 0 and j < n and j - i <= g:
                for x in range(i, j): mark[x] = True
            i = j
        else:
            i += 1
    out, i = [], 0
    while i < n:
        if mark[i]:
            j = i
            while j < n and mark[j]: j += 1
            if j - i >= t: out.append([i, j - 1])
            i = j
        else:
            i += 1
    return out

def gen(rnd, n, limit, p_over, burst=True):
    sp, over = [], rnd.random() < p_over
    for _ in range(n):
        if burst and rnd.random() < 0.15: over = not over
        elif not burst: over = rnd.random() < p_over
        sp.append(rnd.randint(limit + 1, min(300, limit + 60)) if over else rnd.randint(max(0, limit - 60), limit))
    return sp

def stress(rnd):
    n = rnd.randint(1, 15); limit = rnd.randint(0, 299)
    return (gen(rnd, n, limit, rnd.random(), rnd.random() < 0.5), limit, rnd.randint(1, n), rnd.randint(0, n))

examples = [
    ([50, 70, 72, 40, 71, 80, 30, 30, 30, 90, 95], 60, 3, 1),
    ([50, 70, 72, 40, 71, 80, 30, 30, 30, 90, 95], 60, 3, 3),
    ([10, 20], 30, 1, 0),
]
rnd = random.Random(21)
hidden = list(examples)
hidden += [
    ([61], 60, 1, 0), ([60], 60, 1, 0), ([300, 300, 300], 299, 3, 0), ([300, 300, 300], 299, 4, 5),
    ([0, 100, 0, 100, 0, 100, 0], 50, 1, 0),
    ([0, 100, 0, 100, 0, 100, 0], 50, 2, 1),
    ([100, 0, 0, 100], 50, 4, 2),
    ([100, 0, 0, 100], 50, 4, 1),
    ([0, 0, 100, 100, 0, 0], 50, 2, 6),
    ([5] * 10, 0, 10, 0),
    ([0] * 10, 0, 1, 10),
]
for (n, burst, t, g) in [(100, True, 3, 2), (1000, True, 10, 5), (1000, False, 2, 1), (10000, True, 30, 10),
                         (100000, True, 50, 20), (100000, False, 5, 3), (100000, True, 1, 0), (100000, True, 1000, 100)]:
    limit = rnd.randint(40, 120)
    hidden.append((gen(rnd, n, limit, 0.3, burst), limit, t, g))

meta = {"title": "과속 구간 탐지", "tags": ["구현", "구간 병합"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "vector<vector<int>>", "name": "solution",
                      "params": [{"name": "speeds", "type": "vector<int>"}, {"name": "limit", "type": "int"},
                                 {"name": "t", "type": "int"}, {"name": "g", "type": "int"}]}}

statement = r'''
## 문제 설명

차량 운행 기록 장치는 1초마다 속도를 기록합니다. 정수 배열 `speeds`의 `i`번째 원소는 운행을 시작하고 `i`초일 때의 속도입니다. (0초부터 셉니다)

안전 운행 점검을 위해 다음 순서로 **과속 구간**을 찾으려고 합니다.

1. 속도가 `limit`보다 **큰** 초를 과속한 초라고 합니다. 과속한 초가 연속으로 이어진 가장 긴 범위를 하나의 구간으로 묶습니다.
2. 이웃한 두 구간 사이에 과속하지 않은 초가 **`g`초 이하**이면 두 구간과 그 사이를 합쳐 하나의 구간으로 만듭니다. 더 합칠 수 없을 때까지 반복합니다.
3. 합친 뒤 길이(끝 초 - 시작 초 + 1)가 **`t`초 이상**인 구간만 남깁니다.

남은 과속 구간을 `[시작 초, 끝 초]` 형태로 시작 초가 빠른 순서대로 2차원 배열에 담아 return 하도록 solution 함수를 완성해 주세요. 남은 구간이 없다면 빈 배열을 return 합니다.

## 제한사항

- 1 ≤ `speeds`의 길이 ≤ 100,000
- 0 ≤ `speeds`의 원소 ≤ 300
- 0 ≤ `limit` ≤ 300
- 1 ≤ `t` ≤ `speeds`의 길이
- 0 ≤ `g` ≤ `speeds`의 길이

## 입출력 예

| speeds | limit | t | g | result |
|---|---|---|---|---|
| [50, 70, 72, 40, 71, 80, 30, 30, 30, 90, 95] | 60 | 3 | 1 | [[1, 5]] |
| [50, 70, 72, 40, 71, 80, 30, 30, 30, 90, 95] | 60 | 3 | 3 | [[1, 10]] |
| [10, 20] | 30 | 1 | 0 | [] |

## 입출력 예 설명

**입출력 예 #1**

- 과속한 초를 묶으면 [1, 2], [4, 5], [9, 10] 세 구간입니다.
- [1, 2]와 [4, 5] 사이의 과속하지 않은 초는 3초 하나뿐이라 `g` = 1 이하이므로 합쳐서 [1, 5]가 됩니다.
- [1, 5]와 [9, 10] 사이에는 6, 7, 8초 세 개가 있어 합치지 않습니다.
- [1, 5]는 길이가 5, [9, 10]은 길이가 2이므로 길이 3 이상인 [1, 5]만 남습니다.

**입출력 예 #2**

- `g` = 3이므로 세 구간이 모두 합쳐져 [1, 10]이 됩니다.

**입출력 예 #3**

- 과속한 초가 없으므로 빈 배열을 return 합니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

vector<vector<int>> solution(vector<int> speeds, int limit, int t, int g) {
    int n = speeds.size();
    vector<vector<int>> merged;
    for (int i = 0; i < n; ) {
        if (speeds[i] <= limit) { i++; continue; }
        int j = i;
        while (j + 1 < n && speeds[j + 1] > limit) j++;
        if (!merged.empty() && i - merged.back()[1] - 1 <= g) merged.back()[1] = j;
        else merged.push_back({i, j});
        i = j + 1;
    }
    vector<vector<int>> answer;
    for (auto& seg : merged)
        if (seg[1] - seg[0] + 1 >= t) answer.push_back(seg);
    return answer;
}
'''

if __name__ == "__main__":
    ex, hid = build(SET, PID, meta, statement, solution, fast, brute, examples, hidden, stress, stress_n=5000,
                    brute_limit=lambda a: True)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [str(c["output"])[:60] for c in hid[:14]])

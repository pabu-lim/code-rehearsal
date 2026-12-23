import functools, random
from common import build_labeled

SET, PID = "mobility-10", "dispatch-priority"

def fast(requests, maxDistance, m):
    ok = [r for r in requests if r[2] <= maxDistance]
    ok.sort(key=lambda r: (-r[1] * r[3], r[2], r[0]))
    return [r[0] for r in ok[:m]]

def brute(requests, maxDistance, m):
    # 매번 가장 우선인 요청을 하나씩 고르기 (비교 함수로 직접 비교)
    def better(a, b):
        pa, pb = a[1] * a[3], b[1] * b[3]
        if pa != pb: return pa > pb
        if a[2] != b[2]: return a[2] < b[2]
        return a[0] < b[0]
    left = [r for r in requests if not r[2] > maxDistance]
    out = []
    while left and len(out) < m:
        best = left[0]
        for r in left[1:]:
            if better(r, best): best = r
        out.append(best[0]); left.remove(best)
    return out

def rand_reqs(rnd, n, wmax, dmax):
    ids = rnd.sample(range(1, 10**9 + 1), n)
    return [[ids[i], rnd.randint(0, wmax), rnd.randint(0, dmax), rnd.randint(1, 5)] for i in range(n)]

def stress(rnd):
    n = rnd.randint(1, 7)
    reqs = rand_reqs(rnd, n, rnd.choice([3, 10, 10**9]), rnd.choice([5, 100]))
    if rnd.random() < 0.3:  # 동점 많이
        for r in reqs: r[1] = rnd.choice([0, 2, 4]); r[3] = rnd.choice([1, 2]); r[2] = rnd.choice([1, 2])
    return (reqs, rnd.choice([0, 1, 2, 3, 50, 100]), rnd.randint(1, n))

def validate(requests, maxDistance, m):
    assert 1 <= len(requests) <= 30000 and 0 <= maxDistance <= 10**9 and 1 <= m <= len(requests)
    assert len({r[0] for r in requests}) == len(requests)
    assert all(1 <= i <= 10**9 and 0 <= w <= 10**9 and 0 <= d <= 10**9 and 1 <= g <= 5 for i, w, d, g in requests)

examples = [
    ([[1, 10, 500, 2], [2, 25, 300, 1], [3, 5, 100, 5], [4, 30, 2000, 3]], 1000, 2),
    ([[1, 10, 500, 2], [2, 25, 300, 1], [3, 5, 100, 5], [4, 30, 2000, 3]], 50, 2),
    ([[7, 0, 10, 1], [5, 0, 10, 4]], 10, 2),
]
rnd = random.Random(1001)
G = 10**9
H = [("예시", examples[0]), ("예시/빈 결과", examples[1]), ("예시/경계-같음", examples[2])]
H += [
    ("최소", ([[1, 0, 0, 1]], 0, 1)),
    ("최소/빈 결과", ([[1, 0, 1, 1]], 0, 1)),
    ("경계-같음", ([[10, 5, 1000, 1], [11, 9, 1000, 1]], 1000, 2)),       # 거리 = 기준 → 포함
    ("경계-초과", ([[10, 5, 1000, 1], [11, 9, 1001, 1]], 1000, 2)),       # 기준보다 1 멀면 제외
    ("경계-같음", ([[3, 6, 50, 2], [4, 4, 40, 3], [5, 12, 60, 1]], 100, 3)),   # 우선순위 모두 12 → 거리 순
    ("경계-같음", ([[9, 6, 50, 2], [8, 4, 50, 3]], 100, 1)),              # 우선순위·거리 같음 → 번호 작은 것
    ("int 초과", ([[1, G, 0, 5], [2, G - 1, 0, 5], [3, 1, 0, 1]], G, 3)),  # 우선순위 50억
    ("int 초과", ([[1, 429_496_730, 0, 5], [2, 1, 0, 5]], 0, 1)),          # 2^31을 넘는 곱
    ("int 초과", ([[5, 500_000_000, 7, 5], [6, 999_999_999, 7, 3], [7, G, 7, 2]], 7, 3)),
    ("빈 결과", ([[1, 5, 10, 1], [2, 5, 11, 1]], 9, 2)),
    ("m 큼", ([[4, 1, 1, 1], [3, 1, 1, 1], [2, 1, 99, 1]], 50, 3)),
]
for (n, wmax, dmax, frac) in [(10, 10, 100, 0.5), (100, 1000, 1000, 0.7), (1000, G, G, 0.3), (5000, 3, 3, 1.0),
                              (10000, G, 10**4, 0.5), (20000, 100, G, 0.01)]:
    reqs = rand_reqs(rnd, n, wmax, dmax)
    H.append(("무작위", (reqs, int(dmax * frac), rnd.randint(1, n))))
H.append(("최대/int 초과", (rand_reqs(rnd, 30000, G, G), G // 2, 30000)))

meta = {"title": "배차 우선순위", "tags": ["정렬", "오버플로 주의"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "vector<int>", "name": "solution",
                      "params": [{"name": "requests", "type": "vector<vector<int>>"}, {"name": "maxDistance", "type": "int"},
                                 {"name": "m", "type": "int"}]}}

statement = r'''
## 문제 설명

택시 호출 앱이 기다리고 있는 호출들 중에서 먼저 배차할 호출을 고르려고 합니다.

호출 목록 `requests`의 각 원소 `[id, wait, distance, grade]`는 호출 번호, 지금까지 기다린 시간(초), 가장 가까운 택시까지의 거리(m), 회원 등급(1~5)입니다. 배차 순서는 다음 규칙으로 정합니다.

1. 거리가 `maxDistance` **이하**인 호출만 배차할 수 있습니다.
2. **우선순위 점수** = `wait × grade`가 큰 호출이 먼저입니다.
3. 점수가 같으면 거리가 가까운 호출이 먼저입니다.
4. 그것도 같으면 호출 번호가 작은 호출이 먼저입니다.

배차할 수 있는 호출 중 앞에서부터 **최대 `m`개**의 호출 번호를 순서대로 담아 return 하도록 solution 함수를 완성해 주세요. 배차할 수 있는 호출이 `m`개보다 적으면 있는 만큼만 담고, 하나도 없으면 빈 배열을 return 합니다.

## 제한사항

- 1 ≤ `requests`의 길이 ≤ 30,000
  - `requests`의 원소는 `[id, wait, distance, grade]` 형태입니다.
  - 1 ≤ `id` ≤ 1,000,000,000, 호출 번호는 서로 다릅니다.
  - 0 ≤ `wait`, `distance` ≤ 1,000,000,000
  - 1 ≤ `grade` ≤ 5
- 0 ≤ `maxDistance` ≤ 1,000,000,000
- 1 ≤ `m` ≤ `requests`의 길이

## 입출력 예

| requests | maxDistance | m | result |
|---|---|---|---|
| [[1, 10, 500, 2], [2, 25, 300, 1], [3, 5, 100, 5], [4, 30, 2000, 3]] | 1000 | 2 | [3, 2] |
| [[1, 10, 500, 2], [2, 25, 300, 1], [3, 5, 100, 5], [4, 30, 2000, 3]] | 50 | 2 | [] |
| [[7, 0, 10, 1], [5, 0, 10, 4]] | 10 | 2 | [5, 7] |

## 입출력 예 설명

**입출력 예 #1**

- 4번 호출은 거리가 2,000m라 배차할 수 없습니다.
- 점수는 1번 20, 2번 25, 3번 25입니다. 2번과 3번은 점수가 같으므로 더 가까운 3번이 먼저입니다. 앞의 2개는 [3, 2]입니다.

**입출력 예 #2**

- 거리가 50m 이하인 호출이 없습니다.

**입출력 예 #3**

- 두 호출 모두 거리가 기준과 같은 10m라 배차할 수 있습니다. 점수(0)와 거리가 같으므로 번호가 작은 5번이 먼저입니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

vector<int> solution(vector<vector<int>> requests, int maxDistance, int m) {
    vector<vector<int>> ok;
    for (auto& r : requests)
        if (r[2] <= maxDistance) ok.push_back(r);
    sort(ok.begin(), ok.end(), [](const vector<int>& a, const vector<int>& b) {
        long long pa = (long long)a[1] * a[3], pb = (long long)b[1] * b[3];  // 곱이 int를 넘을 수 있다
        if (pa != pb) return pa > pb;
        if (a[2] != b[2]) return a[2] < b[2];
        return a[0] < b[0];
    });
    vector<int> answer;
    for (int i = 0; i < (int)ok.size() && i < m; i++) answer.push_back(ok[i][0]);
    return answer;
}
'''

if __name__ == "__main__":
    ex, hid = build_labeled(SET, PID, meta, statement, solution, fast, brute, examples, H, stress, stress_n=6000,
                            brute_limit=lambda a: len(a[0]) * a[2] <= 3_000_000, validate=validate)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [str(c["output"])[:30] for c in hid[3:17]])

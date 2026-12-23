import heapq, random
from common import build_labeled

SET, PID = "mobility-8", "taxi-stands"

def fast(n, stands):
    if sum(c for _, c in stands) < n: return -1
    def served(T):
        s = 0
        for t, c in stands:
            s += min(c, T // t)
            if s >= n: return s
        return s
    lo, hi = 0, max(t * c for t, c in stands)
    while lo < hi:
        mid = (lo + hi) // 2
        if served(mid) >= n: hi = mid
        else: lo = mid + 1
    return lo

def brute(n, stands):
    # 배차 시각을 작은 것부터 하나씩 꺼내는 시뮬레이션
    if sum(c for _, c in stands) < n: return -1
    pq = [(t, i, 1) for i, (t, c) in enumerate(stands)]
    heapq.heapify(pq)
    last = 0
    for _ in range(n):
        time, i, k = heapq.heappop(pq)
        last = time
        t, c = stands[i]
        if k < c: heapq.heappush(pq, (time + t, i, k + 1))
    return last

def stress(rnd):
    m = rnd.randint(1, 4)
    stands = [[rnd.randint(1, 6), rnd.randint(1, 6)] for _ in range(m)]
    tot = sum(c for _, c in stands)
    return (rnd.randint(1, tot + 2), stands)

def validate(n, stands):
    assert 1 <= n <= 10**9 and 1 <= len(stands) <= 50000
    assert all(1 <= t <= 10**9 and 1 <= c <= 10**9 for t, c in stands)

examples = [
    (5, [[2, 10], [3, 10]]),
    (5, [[2, 1], [3, 2]]),
    (4, [[1, 2], [5, 5]]),
]
rnd = random.Random(803)
G = 10**9
H = [("예시", examples[0]), ("예시/빈 결과", examples[1]), ("예시", examples[2])]
H += [
    ("최소", (1, [[1, 1]])),
    ("경계-같음", (3, [[7, 1], [5, 2]])),               # 정원 합이 정확히 n
    ("경계-초과/빈 결과", (4, [[7, 1], [5, 2]])),       # n이 정원 합보다 1 큼
    ("경계-같음", (6, [[4, 100], [6, 100]])),           # T=12: 3+2=5명, T=16: 4+2=6명
    ("경계-같음", (2, [[3, 1], [3, 1]])),               # 같은 시각에 동시 배차
    ("큰 값", (1, [[G, 1]])),
    ("int 초과", (G, [[G, G]])),                         # 답 10^18
    ("int 초과", (G, [[1, G // 2], [G, G]])),
    ("int 초과", (G, [[1, 1]] * 1000 + [[999_999_937, G]])),
    ("int 초과/경계-초과/빈 결과", (G, [[1, 1_000_000]] * 999 + [[7, 999_999]])),   # 정원 합 999,999,999 = 10억 - 1
    ("int 초과/경계-같음", (999_999_999, [[1, 1_000_000]] * 999 + [[7, 999_999]])),
    ("빈 결과", (10, [[1, 3], [2, 3], [3, 3]])),
]
for (m, tmax, cmax, frac) in [(5, 10, 10, 0.5), (50, 100, 100, 0.8), (500, 10**6, 10**4, 0.3), (5000, G, G, 0.01),
                              (20000, 1000, 50, 0.99), (10000, G, G, 0.5)]:
    st = [[rnd.randint(1, tmax), rnd.randint(1, cmax)] for _ in range(m)]
    tot = sum(c for _, c in st)
    H.append(("무작위", (max(1, min(G, int(tot * frac))), st)))
H.append(("최대/int 초과", (G, [[rnd.randint(G // 2, G), rnd.randint(G // 2, G)] for _ in range(50000)])))

meta = {"title": "승차장 배차", "tags": ["매개변수 탐색", "이분 탐색", "오버플로 주의"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "long long", "name": "solution",
                      "params": [{"name": "n", "type": "int"}, {"name": "stands", "type": "vector<vector<int>>"}]}}

statement = r'''
## 문제 설명

공항에 택시 승차장이 여러 곳 있고, 승객 `n`명이 택시를 기다리고 있습니다. 승객은 아무 승차장이나 이용할 수 있습니다.

승차장 정보 `stands`의 각 원소 `[t, c]`는 그 승차장의 배차 규칙입니다.

- 0분에 운영을 시작하며, `t`분, `2t`분, `3t`분, … 마다 택시가 **한 대씩** 와서 승객 한 명을 태우고 떠납니다.
- 그 승차장에 올 수 있는 택시는 모두 `c`대입니다. `c`대가 모두 떠나면 더 이상 배차하지 않습니다.
- 여러 승차장에서 같은 시각에 택시가 올 수 있습니다.

`n`명이 모두 택시를 타고 떠나는 **가장 이른 시각**(분)을 return 하도록 solution 함수를 완성해 주세요. 모든 승차장의 택시를 다 합쳐도 `n`명을 태울 수 없다면 -1을 return 합니다.

## 제한사항

- 1 ≤ `n` ≤ 1,000,000,000
- 1 ≤ `stands`의 길이 ≤ 50,000
  - `stands`의 원소는 `[t, c]` 형태입니다.
  - 1 ≤ `t` ≤ 1,000,000,000
  - 1 ≤ `c` ≤ 1,000,000,000

## 입출력 예

| n | stands | result |
|---|---|---|
| 5 | [[2, 10], [3, 10]] | 6 |
| 5 | [[2, 1], [3, 2]] | -1 |
| 4 | [[1, 2], [5, 5]] | 10 |

## 입출력 예 설명

**입출력 예 #1**

- 첫 번째 승차장은 2, 4, 6분에, 두 번째 승차장은 3, 6분에 택시가 옵니다. 6분까지 모두 5대가 와서 5명이 떠납니다.
- 5분까지는 3대(2, 3, 4분)뿐이므로 답은 6분입니다.

**입출력 예 #2**

- 두 승차장의 택시를 합쳐도 3대뿐이라 5명을 태울 수 없습니다.

**입출력 예 #3**

- 첫 번째 승차장은 1, 2분에 택시 2대가 오고 끝납니다. 두 번째 승차장은 5, 10분에 택시가 와서, 10분에 4번째 승객이 떠납니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

long long solution(int n, vector<vector<int>> stands) {
    long long capacity = 0, hi = 0;
    for (auto& s : stands) {
        capacity += s[1];
        hi = max(hi, (long long)s[0] * s[1]);  // 마지막 배차 시각: 최대 10^18
    }
    if (capacity < n) return -1;
    // T분까지 떠난 승객 수 = 승차장마다 min(c, T / t)
    auto served = [&](long long T) {
        long long cnt = 0;
        for (auto& s : stands) {
            cnt += min<long long>(s[1], T / s[0]);
            if (cnt >= n) break;
        }
        return cnt;
    };
    long long lo = 0;
    while (lo < hi) {
        long long mid = lo + (hi - lo) / 2;
        if (served(mid) >= n) hi = mid;
        else lo = mid + 1;
    }
    return lo;
}
'''

if __name__ == "__main__":
    ex, hid = build_labeled(SET, PID, meta, statement, solution, fast, brute, examples, H, stress, stress_n=6000,
                            brute_limit=lambda a: a[0] <= 200000, validate=validate)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [c["output"] for c in hid])

import random, itertools
from common import build

SET, PID = "mobility-1", "min-battery-capacity"

def fast(L, stations, k):
    pts = [0] + sorted(stations) + [L]
    lo = max(b - a for a, b in zip(pts, pts[1:]))
    hi = L
    def ok(X):
        cnt, cur = 0, 0   # cur: 마지막 충전 위치
        for i in range(1, len(pts)):
            if pts[i] - cur > X:
                cur = pts[i - 1]; cnt += 1
        return cnt <= k
    while lo < hi:
        mid = (lo + hi) // 2
        if ok(mid): hi = mid
        else: lo = mid + 1
    return lo

def brute(L, stations, k):
    s = sorted(stations)
    best = L
    for r in range(0, min(k, len(s)) + 1):
        for comb in itertools.combinations(s, r):
            pts = [0] + list(comb) + [L]
            best = min(best, max(b - a for a, b in zip(pts, pts[1:])))
    return best

def rand_case(rnd, n, L):
    st = rnd.sample(range(1, L), n)
    rnd.shuffle(st)
    return st

def stress(rnd):
    L = rnd.randint(2, 40)
    n = rnd.randint(1, min(8, L - 1))
    return (L, rand_case(rnd, n, L), rnd.randint(0, n))

examples = [
    (20, [5, 11, 4, 16], 2),
    (10, [3, 7], 0),
    (10, [2, 4, 6, 8], 4),
]
rnd = random.Random(11)
hidden = list(examples)
hidden += [
    (2, [1], 0), (2, [1], 1),
    (1000000000, [1], 1),
    (1000000000, [999999999], 1),
    (1000000000, [500000000], 1),
    (100, [10, 20, 30, 40, 50, 60, 70, 80, 90], 3),
    (100, [90, 80, 70, 60, 50, 40, 30, 20, 10], 8),
    (100, [99, 1, 50], 2),
    (17, [3, 6, 9, 12, 15], 1),
]
for (n, L, kmode) in [(10, 100, "rand"), (30, 1000, "rand"), (1000, 10**6, "small"), (1000, 10**6, "half"),
                      (5000, 10**9, "rand"), (100000, 10**9, "small"), (100000, 10**9, "half"),
                      (20000, 10**9, "all"), (20000, 30000, "small"), (19999, 20000, "rand")]:
    st = rand_case(rnd, n, L)
    k = {"rand": rnd.randint(0, n), "small": rnd.randint(1, 20), "half": n // 2, "all": n}[kmode]
    hidden.append((L, st, k))

meta = {"title": "최소 배터리 용량", "tags": ["이분 탐색", "그리디"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "int", "name": "solution",
                      "params": [{"name": "L", "type": "int"}, {"name": "stations", "type": "vector<int>"},
                                 {"name": "k", "type": "int"}]}}

statement = r'''
## 문제 설명

전기 버스가 일직선 도로의 0km 지점에서 출발해 `L`km 지점의 종점까지 가려고 합니다. 도로 위에는 충전소들이 있으며, 충전소의 위치가 정수 배열 `stations`로 주어집니다.

버스의 배터리로 갈 수 있는 거리를 **배터리 용량**이라고 합니다. 배터리 용량이 `X`km라면 가득 충전된 상태에서 최대 `X`km를 갈 수 있습니다.

- 버스는 배터리가 가득 찬 상태로 출발합니다.
- 충전소에 들르면 배터리를 가득 충전할 수 있습니다.
- 운행 시간을 줄이기 위해 충전은 **최대 `k`번**까지만 할 수 있습니다.

버스가 종점까지 갈 수 있는 **배터리 용량의 최솟값**을 return 하도록 solution 함수를 완성해 주세요.

## 제한사항

- 2 ≤ `L` ≤ 1,000,000,000
- 1 ≤ `stations`의 길이 ≤ 100,000
  - 0 < `stations`의 원소 < `L`
  - `stations`의 원소는 서로 다르며, 정렬되어 있지 않을 수 있습니다.
- 0 ≤ `k` ≤ `stations`의 길이

## 입출력 예

| L | stations | k | result |
|---|---|---|---|
| 20 | [5, 11, 4, 16] | 2 | 9 |
| 10 | [3, 7] | 0 | 10 |
| 10 | [2, 4, 6, 8] | 4 | 2 |

## 입출력 예 설명

**입출력 예 #1**

충전소 두 곳을 골랐을 때 한 번에 달려야 하는 가장 긴 거리는 다음과 같습니다.

| 충전할 곳 | 구간 | 가장 긴 구간 |
|---|---|---|
| 4, 11 | 0→4→11→20 | 9 |
| 5, 11 | 0→5→11→20 | 9 |
| 5, 16 | 0→5→16→20 | 11 |
| 11, 16 | 0→11→16→20 | 11 |

어떻게 골라도 9km보다 짧게 만들 수 없으므로 9를 return 합니다.

**입출력 예 #2**

- 충전할 수 없으므로 한 번에 10km를 가야 합니다.

**입출력 예 #3**

- 모든 충전소에서 충전하면 가장 긴 구간이 2km입니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

int solution(int L, vector<int> stations, int k) {
    vector<int> pts = {0};
    sort(stations.begin(), stations.end());
    pts.insert(pts.end(), stations.begin(), stations.end());
    pts.push_back(L);
    int lo = 0, hi = L;
    for (size_t i = 1; i < pts.size(); i++) lo = max(lo, pts[i] - pts[i - 1]);
    // 용량 X로 k번 이하 충전해 갈 수 있는가 (갈 수 있을 때까지 가다가 충전)
    auto ok = [&](int X) {
        int cnt = 0, cur = 0;
        for (size_t i = 1; i < pts.size(); i++) {
            if (pts[i] - cur > X) { cur = pts[i - 1]; cnt++; }
        }
        return cnt <= k;
    };
    while (lo < hi) {
        int mid = lo + (hi - lo) / 2;
        if (ok(mid)) hi = mid; else lo = mid + 1;
    }
    return lo;
}
'''

if __name__ == "__main__":
    ex, hid = build(SET, PID, meta, statement, solution, fast, brute, examples, hidden, stress, stress_n=4000,
                    brute_limit=lambda a: len(a[1]) <= 12)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [c["output"] for c in hid])

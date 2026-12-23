import bisect, random
from functools import lru_cache
from common import build_labeled

SET, PID = "mobility-9", "travel-pass"

def fast(days, single, passes):
    d = sorted(days); n = len(d)
    dp = [0] * (n + 1)
    for i in range(n - 1, -1, -1):
        best = single + dp[i + 1]
        for dur, price in passes:
            j = bisect.bisect_right(d, d[i] + dur - 1, i)
            best = min(best, price + dp[j])
        dp[i] = best
    return dp[0]

def brute(days, single, passes):
    # 달력의 모든 날에 표를 살 수 있다고 보고 날짜 단위로 계산 (작은 날짜에서만)
    trips = set(days)
    if not trips: return 0
    last = max(trips)
    @lru_cache(maxsize=None)
    def g(t):  # t일 이후의 여행을 모두 덮는 최소 비용 (t일은 아직 아무 표도 없음)
        if t > last: return 0
        best = single + g(t + 1) if t in trips else g(t + 1)
        for dur, price in passes:
            best = min(best, price + g(t + dur))
        return best
    return g(1)

def stress(rnd):
    D = rnd.choice([5, 15, 40])
    days = rnd.sample(range(1, D + 1), rnd.randint(0, min(D, 8)))
    passes = [[rnd.randint(1, 12), rnd.randint(1, 30)] for _ in range(rnd.randint(1, 3))]
    return (days, rnd.randint(1, 12), passes)

def validate(days, single, passes):
    assert len(days) <= 50000 and len(set(days)) == len(days) and all(1 <= x <= 10**9 for x in days)
    assert 1 <= single <= 10**9 and 1 <= len(passes) <= 10 and all(1 <= a <= 10**9 and 1 <= b <= 10**9 for a, b in passes)

examples = [
    ([3, 5, 6, 7, 30], 3000, [[3, 5000], [30, 40000]]),
    ([10], 5, [[1, 3]]),
    ([], 100, [[7, 500]]),
]
rnd = random.Random(903)
G = 10**9
H = [("예시", examples[0]), ("예시", examples[1]), ("예시/빈 결과", examples[2])]
H += [
    ("최소", ([1], 1, [[1, 1]])),
    ("최소", ([G], G, [[G, G]])),
    ("경계-같음", ([1, 7], 10, [[7, 15]])),        # 7일권이 정확히 마지막 날(7일)까지 덮음
    ("경계-초과", ([1, 8], 10, [[7, 15]])),        # 하루 넘어 덮지 못함
    ("경계-같음", ([2, 4], 5, [[3, 10]])),         # 정기권 가격 = 1일권 2장 (같은 비용)
    ("경계-초과", ([2, 4], 5, [[3, 11]])),
    ("int 초과", (list(range(1, 50001)), G, [[1, G]])),                  # 하루 이용권 5만 장: 5×10^13
    ("큰 값", ([G - 1, G], G, [[G, 1]])),                                 # 날짜 + 기간 - 1 = 약 20억 (int 안)
    ("큰 값", ([1, G], 7, [[G, 10]])),                                    # 1일 시작 10억 일권이 10억 일까지 덮음
    ("int 초과", (sorted(rnd.sample(range(1, G + 1), 50000)), G, [[G // 1000, G], [G, G]])),
    ("빈 결과", ([], 1, [[1, 1], [5, 2]])),
    ("동점", ([1, 2, 3], 4, [[3, 12], [2, 8]])),
]
for (n, D, pk, smax) in [(10, 30, 2, 100), (100, 365, 3, 10**4), (1000, 10**4, 3, 10**6), (5000, 10**6, 5, G),
                         (20000, 30000, 10, 100), (50000, 10**5, 4, 10**5)]:
    days = rnd.sample(range(1, D + 1), min(n, D))
    rnd.shuffle(days)
    passes = [[rnd.randint(1, max(2, D // 20)), rnd.randint(1, min(G, smax * 10))] for _ in range(pk)]
    H.append(("무작위", (days, rnd.randint(1, smax), passes)))
H.append(("최대/int 초과", (rnd.sample(range(1, G + 1), 50000), G, [[rnd.randint(1, G), rnd.randint(G // 2, G)] for _ in range(10)])))

meta = {"title": "정기권 고르기", "tags": ["DP", "이분 탐색", "오버플로 주의"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "long long", "name": "solution",
                      "params": [{"name": "days", "type": "vector<int>"}, {"name": "single", "type": "int"},
                                 {"name": "passes", "type": "vector<vector<int>>"}]}}

statement = r'''
## 문제 설명

공유 킥보드 회사는 하루 이용권과 여러 종류의 정기권을 팝니다. 올해 킥보드를 탈 날짜들이 정해져 있을 때, 가장 싸게 표를 사려고 합니다.

- `days`는 킥보드를 타는 날짜들입니다. (1일부터 셉니다)
- 하루 이용권은 `single`원이며, 산 날 하루 동안 탈 수 있습니다.
- 정기권 정보 `passes`의 각 원소 `[duration, price]`는 `price`원에 `duration`일짜리 정기권을 살 수 있다는 뜻입니다. `d`일에 사면 `d`일부터 `d + duration - 1`일까지 탈 수 있습니다.
- 표는 아무 날에나 몇 장이든 살 수 있습니다.

`days`의 모든 날에 킥보드를 탈 수 있도록 표를 살 때의 **최소 비용**을 return 하도록 solution 함수를 완성해 주세요. 타는 날이 없다면 0을 return 합니다.

## 제한사항

- 0 ≤ `days`의 길이 ≤ 50,000
  - 1 ≤ `days`의 원소 ≤ 1,000,000,000
  - `days`의 원소는 서로 다르며, 정렬되어 있지 않을 수 있습니다.
- 1 ≤ `single` ≤ 1,000,000,000
- 1 ≤ `passes`의 길이 ≤ 10
  - 1 ≤ `duration` ≤ 1,000,000,000
  - 1 ≤ `price` ≤ 1,000,000,000

## 입출력 예

| days | single | passes | result |
|---|---|---|---|
| [3, 5, 6, 7, 30] | 3000 | [[3, 5000], [30, 40000]] | 11000 |
| [10] | 5 | [[1, 3]] | 3 |
| [] | 100 | [[7, 500]] | 0 |

## 입출력 예 설명

**입출력 예 #1**

- 3일에 하루 이용권(3,000원), 5일에 3일 정기권(5,000원, 5~7일), 30일에 하루 이용권(3,000원)을 사면 11,000원입니다.
- 3일에 3일 정기권을 사면 3~5일만 덮어서 6, 7일에 하루 이용권이 더 필요하므로 14,000원이 듭니다. 30일 정기권 하나는 40,000원입니다.

**입출력 예 #2**

- 1일 정기권(3원)이 하루 이용권(5원)보다 쌉니다.

**입출력 예 #3**

- 타는 날이 없으므로 표를 살 필요가 없습니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

long long solution(vector<int> days, int single, vector<vector<int>> passes) {
    sort(days.begin(), days.end());
    int n = days.size();
    // dp[i]: i번째 여행 날부터 끝까지 덮는 최소 비용 (합계는 int를 넘을 수 있다)
    vector<long long> dp(n + 1, 0);
    for (int i = n - 1; i >= 0; i--) {
        long long best = (long long)single + dp[i + 1];
        for (auto& p : passes) {
            // 정기권은 여행하는 날 사는 것이 가장 유리하다. 덮는 마지막 날: 약 20억까지 가능
            long long lastDay = (long long)days[i] + p[0] - 1;
            int j = upper_bound(days.begin() + i, days.end(), lastDay) - days.begin();
            best = min(best, p[1] + dp[j]);
        }
        dp[i] = best;
    }
    return dp[0];
}
'''

if __name__ == "__main__":
    ex, hid = build_labeled(SET, PID, meta, statement, solution, fast, brute, examples, H, stress, stress_n=5000,
                            brute_limit=lambda a: (max(a[0]) if a[0] else 0) <= 400, validate=validate)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [c["output"] for c in hid])

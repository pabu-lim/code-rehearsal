import bisect, itertools, random
from common import build

SET, PID = "mobility-2", "call-dispatch"

def fast(calls, rest):
    cs = sorted(calls, key=lambda c: c[1])
    ends = [c[1] for c in cs]
    dp = [0] * (len(cs) + 1)          # dp[i]: 끝나는 시각 순으로 앞 i개 콜만 봤을 때 최대 수익
    for i, (s, e, f) in enumerate(cs):
        j = bisect.bisect_right(ends, s - rest, 0, i)   # end + rest <= s 인 콜 개수
        dp[i + 1] = max(dp[i], dp[j] + f)
    return dp[-1]

def brute(calls, rest):
    best = 0
    n = len(calls)
    for mask in range(1 << n):
        ch = sorted((calls[i] for i in range(n) if mask >> i & 1), key=lambda c: c[0])
        if all(ch[i][1] + rest <= ch[i + 1][0] for i in range(len(ch) - 1)):
            best = max(best, sum(c[2] for c in ch))
    return best

def rand_calls(rnd, n, T, maxlen, fmax):
    out = []
    for _ in range(n):
        s = rnd.randint(0, T - 1)
        e = min(T, s + rnd.randint(1, maxlen))
        out.append([s, e, rnd.randint(1, fmax)])
    return out

def stress(rnd):
    n = rnd.randint(1, 10)
    return (rand_calls(rnd, n, rnd.randint(2, 30), rnd.randint(1, 10), rnd.randint(1, 50)), rnd.randint(0, 5))

examples = [
    ([[1, 3, 50], [3, 5, 20], [6, 19, 100], [2, 100, 150]], 0),
    ([[1, 3, 50], [3, 5, 20], [6, 19, 100], [2, 100, 150]], 1),
    ([[0, 10, 7]], 1000),
]
rnd = random.Random(41)
hidden = list(examples)
hidden += [
    ([[0, 1, 1]], 0),
    ([[0, 5, 10], [5, 10, 10], [10, 15, 10]], 0),
    ([[0, 5, 10], [5, 10, 10], [10, 15, 10]], 1),
    ([[0, 5, 10], [6, 10, 10], [11, 15, 10]], 1),
    ([[0, 1000000, 1000000], [0, 1, 999999], [2, 3, 2]], 1),
    ([[5, 9, 3], [5, 9, 4], [5, 9, 5]], 0),
    ([[0, 2, 1], [1, 3, 1], [2, 4, 1], [3, 5, 1], [4, 6, 1]], 0),
]
# 수익 합이 int를 넘는 경우 (long long 필요): 겹치지 않는 콜 5,000개, 각 1,000,000원 → 50억
hidden.append(([[i * 10, i * 10 + 10, 1000000] for i in range(5000)], 0))
hidden.append(([[i * 10, i * 10 + 10, 1000000] for i in range(5000)], 1))  # 휴식 1분 → 하나 걸러
for (n, T, maxlen, fmax, rest) in [(20, 200, 30, 100, 0), (100, 1000, 100, 1000, 5), (1000, 100000, 5000, 1000000, 10),
                                   (5000, 1000000, 1000, 1000000, 100), (100000, 1000000, 200, 1000000, 0),
                                   (20000, 1000000, 50000, 1000000, 1000), (20000, 1000000, 30, 10, 3)]:
    hidden.append((rand_calls(rnd, n, T, maxlen, fmax), rest))

meta = {"title": "콜 배차 최대 수익", "tags": ["DP", "이분 탐색", "정렬", "오버플로 주의"], "score": 100, "timeLimitSec": 3,
        "signature": {"returnType": "long long", "name": "solution",
                      "params": [{"name": "calls", "type": "vector<vector<int>>"}, {"name": "rest", "type": "int"}]}}

statement = r'''
## 문제 설명

택시 기사 한 명에게 오늘 들어올 호출(콜) 목록이 미리 주어졌습니다. 콜 목록 `calls`의 각 원소 `[start, end, fare]`는 `start`분에 운행을 시작해 `end`분에 끝나고, 수락하면 `fare`원을 번다는 뜻입니다.

기사는 원하는 콜만 골라 수락할 수 있지만, 다음 규칙을 지켜야 합니다.

- 한 번에 콜 하나만 운행할 수 있습니다.
- 운행을 마친 뒤에는 최소 `rest`분을 쉬어야 다음 콜을 시작할 수 있습니다. 즉, 어떤 콜이 `end`분에 끝났다면 다음 콜의 시작 시각은 `end + rest` 이상이어야 합니다.

기사가 벌 수 있는 **최대 수익**을 return 하도록 solution 함수를 완성해 주세요.

## 제한사항

- 1 ≤ `calls`의 길이 ≤ 100,000
  - `calls`의 원소는 `[start, end, fare]` 형태입니다.
  - 0 ≤ `start` < `end` ≤ 1,000,000
  - 1 ≤ `fare` ≤ 1,000,000
- 0 ≤ `rest` ≤ 1,000

## 입출력 예

| calls | rest | result |
|---|---|---|
| [[1, 3, 50], [3, 5, 20], [6, 19, 100], [2, 100, 150]] | 0 | 170 |
| [[1, 3, 50], [3, 5, 20], [6, 19, 100], [2, 100, 150]] | 1 | 150 |
| [[0, 10, 7]] | 1000 | 7 |

## 입출력 예 설명

**입출력 예 #1**

- 쉬는 시간이 없으므로 3분에 끝나는 콜 바로 다음에 3분에 시작하는 콜을 탈 수 있습니다.
- [1, 3], [3, 5], [6, 19]를 수락하면 50 + 20 + 100 = 170원으로 가장 많이 법니다.

**입출력 예 #2**

- 1분을 쉬어야 하므로 [1, 3] 다음에 [3, 5]는 탈 수 없습니다.
- [1, 3]과 [6, 19]를 타면 150원, [2, 100] 하나만 타도 150원입니다. 최대 수익은 150원입니다.

**입출력 예 #3**

- 콜이 하나뿐이므로 7원입니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

long long solution(vector<vector<int>> calls, int rest) {
    sort(calls.begin(), calls.end(), [](auto& a, auto& b) { return a[1] < b[1]; });
    int n = calls.size();
    vector<int> ends(n);
    for (int i = 0; i < n; i++) ends[i] = calls[i][1];
    vector<long long> dp(n + 1, 0);  // dp[i]: 끝나는 시각 순으로 앞 i개 콜까지 봤을 때 최대 수익
    for (int i = 0; i < n; i++) {
        // end + rest <= start 인 콜의 개수
        int j = upper_bound(ends.begin(), ends.begin() + i, calls[i][0] - rest) - ends.begin();
        dp[i + 1] = max(dp[i], dp[j] + calls[i][2]);
    }
    return dp[n];
}
'''

if __name__ == "__main__":
    ex, hid = build(SET, PID, meta, statement, solution, fast, brute, examples, hidden, stress, stress_n=4000,
                    brute_limit=lambda a: len(a[0]) <= 12)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [c["output"] for c in hid])

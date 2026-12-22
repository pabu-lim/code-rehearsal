import random
from common import build

SET, PID = "mobility-5", "traffic-window"

def fast(counts, K):
    best = None
    s, cur = 0, 0
    for e, v in enumerate(counts):
        cur += v
        while cur - counts[s] >= K and s < e:
            cur -= counts[s]; s += 1
        if cur >= K and (best is None or e - s < best[1] - best[0]):
            best = [s, e]
    return best or [-1, -1]

def brute(counts, K):
    n = len(counts)
    pre = [0]
    for v in counts: pre.append(pre[-1] + v)
    for L in range(1, n + 1):
        for s in range(0, n - L + 1):
            if pre[s + L] - pre[s] >= K: return [s, s + L - 1]
    return [-1, -1]

def stress(rnd):
    n = rnd.randint(1, 12)
    counts = [rnd.choice([0, 0, rnd.randint(0, 5), rnd.randint(0, 20)]) for _ in range(n)]
    return (counts, rnd.randint(1, max(1, sum(counts) + 3)))

examples = [
    ([3, 1, 4, 1, 5, 9, 2, 6], 15),
    ([1, 2, 3], 7),
    ([0, 0, 5, 0, 5], 5),
]
rnd = random.Random(502)
hidden = list(examples)
M = 100000
hidden += [
    ([7], 7), ([7], 8), ([0], 1), ([0, 0, 0], 1),
    ([5, 5, 5, 5], 10), ([1, 9, 1, 9, 1], 10), ([10, 0, 0, 0, 10], 20), ([4, 4, 9, 4, 4], 9),
    ([M] * 100000, 10**10),          # 합이 정확히 100억 (int로 더하면 넘침)
    ([M] * 100000, 10**10 + 1),
    ([M] * 100000, 9 * 10**9 + 1),
    ([1] * 100000, 100000), ([1] * 99999 + [100000], 100000),
]
for (n, mode, kfrac) in [(100, "rand", 0.1), (1000, "sparse", 0.05), (10000, "rand", 0.01), (100000, "rand", 0.001),
                         (100000, "sparse", 0.3), (100000, "rand", 0.9), (100000, "spiky", 0.02), (50000, "rand", 2.0)]:
    if mode == "rand": counts = [rnd.randint(0, M) for _ in range(n)]
    elif mode == "sparse": counts = [rnd.randint(0, M) if rnd.random() < 0.05 else 0 for _ in range(n)]
    else: counts = [M if rnd.random() < 0.01 else rnd.randint(0, 10) for _ in range(n)]
    K = max(1, int(sum(counts) * kfrac))
    hidden.append((counts, K))
for _c in hidden:
    assert 1 <= len(_c[0]) <= 100000 and all(0 <= v <= M for v in _c[0]) and 1 <= _c[1] <= 10**15

meta = {"title": "교통량 집중 구간", "tags": ["투 포인터", "오버플로 주의"], "score": 100, "timeLimitSec": 1,
        "signature": {"returnType": "vector<int>", "name": "solution",
                      "params": [{"name": "counts", "type": "vector<int>"}, {"name": "K", "type": "long long"}]}}

statement = r'''
## 문제 설명

도로 위 감지기가 1분마다 지나간 차량 수를 기록했습니다. 정수 배열 `counts`의 `i`번째 원소는 `i`분(0분부터 셉니다) 동안 지나간 차량 수입니다.

교통 분석팀은 차량이 짧은 시간에 몰린 구간을 찾으려고 합니다. **연속된 몇 분 동안 지나간 차량 수의 합이 `K` 이상**인 구간 중 **가장 짧은 구간**을 찾아 `[시작 분, 끝 분]`으로 return 하도록 solution 함수를 완성해 주세요.

- 가장 짧은 구간이 여러 개라면 시작 분이 가장 빠른 구간을 return 합니다.
- 그런 구간이 없다면 `[-1, -1]`을 return 합니다.

## 제한사항

- 1 ≤ `counts`의 길이 ≤ 100,000
- 0 ≤ `counts`의 원소 ≤ 100,000
- 1 ≤ `K` ≤ 1,000,000,000,000,000

## 입출력 예

| counts | K | result |
|---|---|---|
| [3, 1, 4, 1, 5, 9, 2, 6] | 15 | [3, 5] |
| [1, 2, 3] | 7 | [-1, -1] |
| [0, 0, 5, 0, 5] | 5 | [2, 2] |

## 입출력 예 설명

**입출력 예 #1**

- 2분짜리 구간의 합은 최대 14(5 + 9)라서 15에 못 미칩니다.
- 3분짜리 구간 중 합이 15 이상인 것은 [3, 5](1 + 5 + 9 = 15), [4, 6](16), [5, 7](17)이고, 그중 시작이 가장 빠른 [3, 5]를 return 합니다.

**입출력 예 #2**

- 전체 합이 6이므로 7 이상인 구간이 없습니다.

**입출력 예 #3**

- 2분 하나만으로 합이 5가 되므로 [2, 2]입니다. 4분도 합이 5이지만 시작이 더 빠른 2분을 고릅니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

vector<int> solution(vector<int> counts, long long K) {
    int n = counts.size();
    vector<int> answer = {-1, -1};
    long long sum = 0;  // 합은 최대 100억이라 int를 넘는다
    int s = 0;
    for (int e = 0; e < n; e++) {
        sum += counts[e];
        // 앞쪽을 빼도 K 이상이면 줄인다 (원소가 0 이상이라 투 포인터가 성립)
        while (s < e && sum - counts[s] >= K) sum -= counts[s++];
        if (sum >= K && (answer[0] == -1 || e - s < answer[1] - answer[0])) answer = {s, e};
    }
    return answer;
}
'''

if __name__ == "__main__":
    ex, hid = build(SET, PID, meta, statement, solution, fast, brute, examples, hidden, stress, stress_n=5000,
                    brute_limit=lambda a: len(a[0]) <= 300)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [c["output"] for c in hid])

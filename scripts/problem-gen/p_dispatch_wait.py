import heapq, random
from common import build

SET, PID = "mobility-3", "dispatch-queue"

def fast(k, requests):
    order = sorted(range(len(requests)), key=lambda i: (requests[i][0], i))
    free = list(range(1, k + 1))          # 비어 있는 택시 (번호 순)
    heapq.heapify(free)
    busy = []                             # (끝나는 시각, 번호)
    cnt = [0] * (k + 1)
    clock = 0                             # 앞 요청이 배정된 시각 (요청은 순서대로 배정)
    for i in order:
        t, d = requests[i]
        now = max(t, clock)
        while busy and busy[0][0] <= now:
            _, tid = heapq.heappop(busy); heapq.heappush(free, tid)
        if not free:
            end, tid = heapq.heappop(busy)
            now = end
            heapq.heappush(free, tid)
            while busy and busy[0][0] <= now:
                _, t2 = heapq.heappop(busy); heapq.heappush(free, t2)
        tid = heapq.heappop(free)
        cnt[tid] += 1
        heapq.heappush(busy, (now + d, tid))
        clock = now
    return cnt[1:]

def brute(k, requests):
    order = sorted(range(len(requests)), key=lambda i: (requests[i][0], i))
    free_at = [0] * (k + 1)
    cnt = [0] * (k + 1)
    prev = 0
    for i in order:
        t, d = requests[i]
        start = max(t, prev)
        # 시작 시각에 비어 있는 택시가 없으면, 가장 먼저 비는 시각까지 기다린다
        if all(free_at[j] > start for j in range(1, k + 1)):
            start = min(free_at[1:])
        cands = [j for j in range(1, k + 1) if free_at[j] <= start]
        j = min(cands)
        cnt[j] += 1
        free_at[j] = start + d
        prev = start
    return cnt[1:]

def rand_req(rnd, n, T, dmax):
    return [[rnd.randint(0, T), rnd.randint(1, dmax)] for _ in range(n)]

def stress(rnd):
    k = rnd.randint(1, 4)
    return (k, rand_req(rnd, rnd.randint(1, 10), rnd.randint(0, 20), rnd.randint(1, 15)))

examples = [
    (2, [[0, 10], [1, 5], [2, 3], [20, 1]]),
    (3, [[0, 5], [0, 5], [0, 5], [5, 1], [5, 1]]),
    (1, [[10, 1], [0, 20]]),
]
rnd = random.Random(303)
hidden = list(examples)
hidden += [
    (1, [[0, 1]]),
    (5, [[0, 1]]),
    (3, [[0, 10], [0, 1], [1, 1], [2, 1], [3, 1]]),            # 2번이 먼저 비어도, 동시에 비어 있으면 번호 작은 택시
    (3, [[0, 10], [0, 10], [0, 3], [5, 1], [5, 1], [5, 1]]),
    (2, [[0, 5], [0, 5], [0, 5], [0, 5], [0, 5]]),           # 모두 기다림: 같은 시각에 비면 번호 작은 택시
    (2, [[5, 3], [5, 3], [0, 100], [100, 1]]),
    (4, [[1000000000, 1000000]] * 8),
]
# 대기 시간이 길게 누적되어 시각이 int를 넘는 경우 (끝나는 시각 ~ 1e9 + 1e11)
hidden.append((1, [[1000000000, 1000000] for _ in range(3000)]))
hidden.append((3, [[1000000000 - i, 1000000] for i in range(9000)]))
for (k, n, T, dmax) in [(2, 20, 50, 10), (5, 200, 1000, 50), (10, 2000, 10000, 100), (100, 20000, 10**6, 1000),
                        (1000, 20000, 10**9, 10**6), (3, 20000, 10**5, 10), (100000, 100000, 10**5, 10**6)]:
    hidden.append((k, rand_req(rnd, n, T, dmax)))

# 시각을 int로 계산하면 넘쳐서 답이 달라지는 케이스 (무작위 탐색으로 찾음)
import json as _json, os as _os
for _k, _r in _json.load(open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "extra_dispatch.json"))):
    hidden.append((_k, _r))

meta = {"title": "배차 대기열", "tags": ["우선순위 큐", "시뮬레이션", "오버플로 주의"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "vector<int>", "name": "solution",
                      "params": [{"name": "k", "type": "int"}, {"name": "requests", "type": "vector<vector<int>>"}]}}

statement = r'''
## 문제 설명

택시 회사에 1번부터 `k`번까지 번호가 붙은 택시 `k`대가 있습니다. 0분에는 모든 택시가 비어 있습니다.

호출 목록 `requests`의 각 원소 `[t, d]`는 `t`분에 호출이 들어왔고, 배정되면 그 택시가 `d`분 동안 운행한다는 뜻입니다. 호출은 다음 규칙으로 배정합니다.

1. 호출은 들어온 시각 `t`가 빠른 순서대로, `t`가 같으면 `requests`에 먼저 나온 순서대로 **한 건씩 차례로** 배정합니다. 앞의 호출이 배정되기 전에는 뒤의 호출을 배정하지 않습니다.
2. 호출을 배정하는 시각에 **비어 있는 택시가 있으면**, 그중 **번호가 가장 작은 택시**를 배정합니다.
3. 비어 있는 택시가 없으면 택시가 빌 때까지 기다렸다가, **가장 먼저 비는 택시**를 배정합니다. 같은 시각에 여러 대가 비면 그중 번호가 가장 작은 택시를 배정합니다.
4. `s`분에 배정된 택시는 `s + d`분에 다시 비며, 그 시각에 바로 다른 호출을 받을 수 있습니다.

각 택시가 처리한 호출 수를 택시 번호 순서대로 배열에 담아 return 하도록 solution 함수를 완성해 주세요.

## 제한사항

- 1 ≤ `k` ≤ 100,000
- 1 ≤ `requests`의 길이 ≤ 100,000
  - `requests`의 원소는 `[t, d]` 형태입니다.
  - 0 ≤ `t` ≤ 1,000,000,000
  - 1 ≤ `d` ≤ 1,000,000
  - `requests`는 `t` 순서로 정렬되어 있지 않을 수 있습니다.

## 입출력 예

| k | requests | result |
|---|---|---|
| 2 | [[0, 10], [1, 5], [2, 3], [20, 1]] | [2, 2] |
| 3 | [[0, 5], [0, 5], [0, 5], [5, 1], [5, 1]] | [2, 2, 1] |
| 1 | [[10, 1], [0, 20]] | [2] |

## 입출력 예 설명

**입출력 예 #1**

| 호출 | 배정 시각 | 택시 | 다시 비는 시각 |
|---|---|---|---|
| [0, 10] | 0 | 1번 | 10 |
| [1, 5] | 1 | 2번 | 6 |
| [2, 3] | 6 (2번이 빌 때까지 기다림) | 2번 | 9 |
| [20, 1] | 20 (둘 다 비어 있음) | 1번 | 21 |

**입출력 예 #2**

- 0분 호출 세 건이 1, 2, 3번에 배정되고, 세 대 모두 5분에 빕니다.
- 5분 호출 두 건은 비어 있는 택시 중 번호가 작은 1번, 2번에 차례로 배정됩니다.

**입출력 예 #3**

- 0분 호출이 먼저 배정되어 1번 택시가 20분에 빕니다. 10분 호출은 20분까지 기다렸다가 1번 택시에 배정됩니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

vector<int> solution(int k, vector<vector<int>> requests) {
    int n = requests.size();
    vector<int> order(n);
    iota(order.begin(), order.end(), 0);
    stable_sort(order.begin(), order.end(), [&](int a, int b) { return requests[a][0] < requests[b][0]; });

    priority_queue<int, vector<int>, greater<int>> freeTaxi;  // 비어 있는 택시 번호
    for (int i = 1; i <= k; i++) freeTaxi.push(i);
    // (다시 비는 시각, 번호) — 시각이 int를 넘을 수 있다
    priority_queue<pair<long long, int>, vector<pair<long long, int>>, greater<>> busy;
    vector<int> cnt(k + 1, 0);
    long long clock = 0;
    for (int i : order) {
        long long now = max<long long>(requests[i][0], clock);
        while (!busy.empty() && busy.top().first <= now) { freeTaxi.push(busy.top().second); busy.pop(); }
        if (freeTaxi.empty()) {
            now = busy.top().first;
            while (!busy.empty() && busy.top().first <= now) { freeTaxi.push(busy.top().second); busy.pop(); }
        }
        int taxi = freeTaxi.top(); freeTaxi.pop();
        cnt[taxi]++;
        busy.push({now + requests[i][1], taxi});
        clock = now;
    }
    return vector<int>(cnt.begin() + 1, cnt.end());
}
'''

if __name__ == "__main__":
    ex, hid = build(SET, PID, meta, statement, solution, fast, brute, examples, hidden, stress, stress_n=5000,
                    brute_limit=lambda a: a[0] * len(a[1]) <= 3_000_000)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [str(c["output"])[:50] for c in hid[3:11]])

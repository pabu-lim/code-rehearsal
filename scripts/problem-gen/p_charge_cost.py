import heapq, random
from common import build

SET, PID = "mobility-5", "min-charge-cost"

def fast(L, stations, C):
    # 그리디: 갈 수 있는 범위에 더 싼 충전소가 있으면 거기까지만, 없으면 가득(또는 도착에 필요한 만큼) 충전
    st = sorted(stations) + [[L, 0]]
    n = len(st) - 1
    for i in range(n):
        if st[i + 1][0] - st[i][0] > C: return -1
    i, fuel, cost = 0, 0, 0
    while i < n:
        pos, price = st[i]
        j = i + 1
        cheaper = -1
        while j <= n and st[j][0] - pos <= C:
            if st[j][1] < price: cheaper = j; break
            j += 1
        if cheaper != -1:
            need = st[cheaper][0] - pos
            if fuel < need: cost += (need - fuel) * price; fuel = need
            fuel -= need; i = cheaper
        else:
            target = min(C, L - pos)
            if fuel < target: cost += (target - fuel) * price; fuel = target
            fuel -= st[i + 1][0] - pos; i += 1
    return cost

def brute(L, stations, C):
    # (충전소 번호, 남은 배터리) 상태의 다익스트라: 1km 충전 또는 다음 충전소로 이동
    st = sorted(stations) + [[L, 0]]
    n = len(st) - 1
    dist = {(0, 0): 0}
    pq = [(0, 0, 0)]
    while pq:
        d, i, f = heapq.heappop(pq)
        if d > dist.get((i, f), float("inf")): continue
        if i == n: return d
        moves = []
        if f < C: moves.append((d + st[i][1], i, f + 1))
        g = st[i + 1][0] - st[i][0]
        if f >= g: moves.append((d, i + 1, f - g))
        for nd, ni, nf in moves:
            if nd < dist.get((ni, nf), float("inf")):
                dist[(ni, nf)] = nd; heapq.heappush(pq, (nd, ni, nf))
    return -1

def rand_case(rnd, L, n, C, pmax, feasible=True):
    if feasible:
        # 간격이 C를 넘지 않게 충전소 배치
        pos = {0}
        while len(pos) < n:
            pos.add(rnd.randint(1, L - 1))
        ps = sorted(pos)
        # 큰 간격이 있으면 메우기
        fixed, prev = [0], 0
        for p in ps[1:] + [L]:
            while p - prev > C:
                prev += rnd.randint(max(1, C // 2), C); fixed.append(prev)
            if p < L: fixed.append(p)
            prev = p
        ps = sorted(set(fixed))[:1000]
    else:
        ps = sorted({0} | {rnd.randint(1, L - 1) for _ in range(n - 1)})
    sts = [[p, rnd.randint(1, pmax)] for p in ps]
    rnd.shuffle(sts)
    return (L, sts, C)

def stress(rnd):
    L = rnd.randint(1, 30)
    n = rnd.randint(1, min(L, 7))
    C = rnd.randint(1, 15)
    return rand_case(rnd, L, n, C, rnd.choice([3, 10, 100]), rnd.random() < 0.7)

examples = [
    (12, [[0, 3], [5, 10], [8, 1]], 8),
    (10, [[0, 5], [4, 2], [7, 8]], 6),
    (10, [[0, 1], [3, 1]], 5),
]
rnd = random.Random(503)
hidden = list(examples)
hidden += [
    (1, [[0, 10000]], 1),
    (1000, [[0, 1]], 1000),
    (1001, [[0, 1]], 1000),
    (10, [[0, 5], [5, 5]], 5),
    (10, [[5, 1], [0, 9]], 10),          # 정렬되지 않은 입력, 처음부터 끝까지 갈 수 있어도 싼 곳에서
    (10, [[0, 2], [3, 2], [6, 2]], 4),
    (9, [[0, 1], [3, 100], [6, 100]], 9),
    (20, [[0, 5], [5, 4], [10, 3], [15, 2]], 5),
    (20, [[0, 2], [5, 3], [10, 4], [15, 5]], 10),
    (20, [[0, 2], [5, 3], [10, 4], [15, 5]], 20),
]
# 비용이 int를 넘는 경우: 100만 km, 충전소 1000곳(1000km 간격), 가격 10,000 → 100억
hidden.append((1000000, [[i * 1000, 10000] for i in range(1000)], 1000))
hidden.append((1000000, [[i * 1000, 10000 - i] for i in range(1000)], 1000))
hidden.append((1000000, [[i * 1000, 1 + i * 10] for i in range(1000)], 1000))
def feasible_case(rnd, L, C, lo_frac, pmax, extra=0):
    # 간격이 lo_frac*C ~ C 인 충전소를 깔아 반드시 도착할 수 있게, 남는 자리에 무작위 충전소 추가
    ps, p = [0], 0
    while L - p > C:
        p += rnd.randint(max(1, int(C * lo_frac)), C); ps.append(p)
    pool = set(ps)
    while len(pool) < min(1000, len(ps) + extra):
        pool.add(rnd.randint(1, L - 1))
    sts = [[q, rnd.randint(1, pmax)] for q in sorted(pool)]
    rnd.shuffle(sts)
    return (L, sts, C)

for (L, C, lo, pmax, extra) in [(100, 20, 0.3, 50, 5), (1000, 100, 0.3, 1000, 20), (10000, 200, 0.5, 10000, 100),
                                (100000, 1000, 0.3, 10000, 800), (990000, 1000, 0.995, 10000, 0), (500000, 1000, 0.7, 10, 200),
                                (35000, 77, 0.3, 10000, 100), (300000, 1000, 0.5, 10000, 400)]:
    hidden.append(feasible_case(rnd, L, C, lo, pmax, extra))
hidden.append(rand_case(rnd, 100000, 300, 500, 10000, False))   # 간격이 커서 도착 불가
for _c in hidden:
    L, sts, C = _c
    ps = [s[0] for s in sts]
    assert 1 <= L <= 10**6 and 1 <= len(sts) <= 1000 and 1 <= C <= 1000
    assert 0 in ps and len(set(ps)) == len(ps) and all(0 <= p < L for p in ps) and all(1 <= s[1] <= 10000 for s in sts)

meta = {"title": "충전 비용 최소화", "tags": ["DP", "그리디", "오버플로 주의"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "long long", "name": "solution",
                      "params": [{"name": "L", "type": "int"}, {"name": "stations", "type": "vector<vector<int>>"},
                                 {"name": "C", "type": "int"}]}}

statement = r'''
## 문제 설명

전기 트럭이 일직선 도로의 0km 지점에서 출발해 `L`km 지점까지 화물을 옮기려고 합니다. 트럭의 배터리는 **비어 있는 상태**로 출발하며, 도로 위 충전소에서 충전할 수 있습니다.

충전소 정보 `stations`의 각 원소 `[pos, price]`는 `pos`km 지점에 있는 충전소에서 **1km를 갈 수 있는 만큼 충전하는 데 `price`원**이 든다는 뜻입니다.

- 트럭은 1km를 갈 때마다 1km만큼의 배터리를 씁니다.
- 배터리에는 최대 `C`km만큼 충전할 수 있습니다.
- 충전소에서는 1km 단위로 원하는 만큼 충전할 수 있으며, 충전하지 않고 지나가도 됩니다.
- 0km 지점에는 항상 충전소가 있습니다.

`L`km 지점까지 가는 데 드는 **최소 충전 비용**을 return 하도록 solution 함수를 완성해 주세요. 도착할 수 없다면 -1을 return 합니다.

## 제한사항

- 1 ≤ `L` ≤ 1,000,000
- 1 ≤ `stations`의 길이 ≤ 1,000
  - `stations`의 원소는 `[pos, price]` 형태입니다.
  - 0 ≤ `pos` < `L`, 모든 `pos`는 서로 다르며, `pos`가 0인 충전소가 반드시 있습니다.
  - 1 ≤ `price` ≤ 10,000
  - `stations`는 `pos` 순서로 정렬되어 있지 않을 수 있습니다.
- 1 ≤ `C` ≤ 1,000

## 입출력 예

| L | stations | C | result |
|---|---|---|---|
| 12 | [[0, 3], [5, 10], [8, 1]] | 8 | 28 |
| 10 | [[0, 5], [4, 2], [7, 8]] | 6 | 32 |
| 10 | [[0, 1], [3, 1]] | 5 | -1 |

## 입출력 예 설명

**입출력 예 #1**

- 0km에서 8km만큼 충전(3 × 8 = 24원)하면 5km 충전소를 지나쳐 8km 충전소까지 갈 수 있습니다.
- 8km 충전소에서 4km만큼 충전(1 × 4 = 4원)해 12km에 도착합니다. 모두 28원입니다.
- 0km에서 5km만큼만 충전하고 5km 충전소에서 3km를 충전하면 15 + 30 + 4 = 49원으로 더 비쌉니다.

**입출력 예 #2**

- 0km에서 4km만큼 충전(20원)해 4km 충전소까지 갑니다.
- 4km 충전소가 7km 충전소보다 싸므로 남은 6km를 모두 4km 충전소에서 충전(12원)합니다. 모두 32원입니다.

**입출력 예 #3**

- 3km 충전소에서 10km 지점까지 7km를 한 번에 가야 하는데, 배터리는 최대 5km까지만 충전할 수 있습니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

long long solution(int L, vector<vector<int>> stations, int C) {
    sort(stations.begin(), stations.end());
    stations.push_back({L, 0});  // 도착 지점
    const long long INF = LLONG_MAX / 4;
    // dp[f]: 현재 충전소에 배터리 f로 도착했을 때까지의 최소 비용 (비용은 최대 100억이라 long long)
    vector<long long> dp(C + 1, INF);
    dp[0] = 0;
    int n = stations.size() - 1;
    for (int i = 0; i < n; i++) {
        // 1km씩 충전
        for (int f = 1; f <= C; f++) dp[f] = min(dp[f], dp[f - 1] + stations[i][1]);
        // 다음 지점으로 이동
        int gap = stations[i + 1][0] - stations[i][0];
        vector<long long> next(C + 1, INF);
        for (int f = gap; f <= C; f++) next[f - gap] = dp[f];
        dp = next;
    }
    long long ans = *min_element(dp.begin(), dp.end());
    return ans >= INF ? -1 : ans;
}
'''

if __name__ == "__main__":
    ex, hid = build(SET, PID, meta, statement, solution, fast, brute, examples, hidden, stress, stress_n=5000,
                    brute_limit=lambda a: len(a[1]) * (a[2] + 1) <= 20000)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [c["output"] for c in hid])

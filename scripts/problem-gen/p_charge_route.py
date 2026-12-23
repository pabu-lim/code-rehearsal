import heapq, random
from common import build_labeled

SET, PID = "mobility-11", "charge-route"

def fast(n, roads, chargers):
    adj = [[] for _ in range(n + 1)]
    for a, b, w in roads: adj[a].append((b, w)); adj[b].append((a, w))
    ct = [None] * (n + 1)
    for v, t in chargers: ct[v] = t if ct[v] is None else min(ct[v], t)
    INF = float("inf")
    dist = [[INF, INF] for _ in range(n + 1)]   # dist[v][충전했는가]
    dist[1][0] = 0; pq = [(0, 1, 0)]
    while pq:
        d, u, s = heapq.heappop(pq)
        if d > dist[u][s]: continue
        if u == n and s == 1: return d
        if s == 0 and ct[u] is not None and d + ct[u] < dist[u][1]:
            dist[u][1] = d + ct[u]; heapq.heappush(pq, (dist[u][1], u, 1))
        for v, w in adj[u]:
            if d + w < dist[v][s]: dist[v][s] = d + w; heapq.heappush(pq, (d + w, v, s))
    return -1

def brute(n, roads, chargers):
    # 플로이드-워셜로 모든 쌍 최단 거리를 구한 뒤, 충전할 곳을 하나씩 정해 본다
    INF = float("inf")
    D = [[INF] * (n + 1) for _ in range(n + 1)]
    for i in range(n + 1): D[i][i] = 0
    for a, b, w in roads:
        if w < D[a][b]: D[a][b] = D[b][a] = w
    for k in range(1, n + 1):
        for i in range(1, n + 1):
            for j in range(1, n + 1):
                if D[i][k] + D[k][j] < D[i][j]: D[i][j] = D[i][k] + D[k][j]
    best = INF
    for v, t in chargers: best = min(best, D[1][v] + t + D[v][n])
    return -1 if best == INF else best

def rand_case(rnd, n, m, wmax, k, tmax, connected=True):
    roads = []
    if connected:
        for v in range(2, n + 1): roads.append([rnd.randint(1, v - 1), v, rnd.randint(1, wmax)])
    while len(roads) < m:
        a, b = rnd.randint(1, n), rnd.randint(1, n)
        if a != b: roads.append([a, b, rnd.randint(1, wmax)])
    rnd.shuffle(roads)
    roads = [[b, a, w] if rnd.random() < 0.5 else [a, b, w] for a, b, w in roads]
    nodes = rnd.sample(range(1, n + 1), min(k, n))
    return (n, roads, [[v, rnd.randint(1, tmax)] for v in nodes])

def stress(rnd):
    n = rnd.randint(2, 7)
    return rand_case(rnd, n, rnd.randint(0, 10), rnd.choice([3, 20, 10**9]), rnd.randint(0, n), rnd.choice([1, 10, 10**9]), rnd.random() < 0.6)

def validate(n, roads, chargers):
    assert 2 <= n <= 10000 and len(roads) <= 30000 and len(chargers) <= n
    assert all(1 <= a <= n and 1 <= b <= n and a != b and 1 <= w <= 10**9 for a, b, w in roads)
    assert len({v for v, _ in chargers}) == len(chargers) and all(1 <= v <= n and 1 <= t <= 10**9 for v, t in chargers)

examples = [
    (4, [[1, 2, 3], [2, 4, 3], [1, 3, 1], [3, 4, 1]], [[2, 1], [3, 10]]),
    (3, [[1, 2, 5]], [[2, 1]]),
    (3, [[1, 2, 4], [2, 3, 4], [1, 3, 10]], [[1, 3], [3, 2]]),
]
rnd = random.Random(1102)
G = 10**9
H = [("예시", examples[0]), ("예시/빈 결과", examples[1]), ("예시", examples[2])]
H += [
    ("최소", (2, [[1, 2, 1]], [[1, 1]])),
    ("최소", (2, [[2, 1, 1]], [[2, 1]])),                   # 도착지에서 충전
    ("최소/빈 결과", (2, [[1, 2, 1]], [])),                  # 충전소 없음
    ("경계-같음", (4, [[1, 2, 5], [2, 4, 5], [1, 3, 4], [3, 4, 4]], [[2, 3], [3, 5]])),   # 13 = 13
    ("경계-초과", (4, [[1, 2, 5], [2, 4, 5], [1, 3, 4], [3, 4, 4]], [[2, 3], [3, 6]])),   # 13 < 14
    ("경계-초과", (3, [[1, 2, 10], [2, 3, 10], [1, 3, 1]], [[2, 1]])),       # 충전소를 들렀다 돌아오는 길
    ("경계-같음", (4, [[1, 2, 2], [2, 3, 2], [3, 4, 2], [1, 4, 100]], [[3, 1]])),
    ("빈 결과", (4, [[1, 2, 1], [3, 4, 1]], [[2, 1], [3, 1]])),               # 충전소는 있지만 도착지로 못 감
    ("빈 결과", (4, [[1, 2, 1], [3, 4, 1]], [[3, 1], [4, 1]])),               # 출발지에서 충전소로 못 감
    ("int 초과", (3, [[1, 2, G], [2, 3, G]], [[2, G]])),                     # 30억
    ("int 초과", (10000, [[i, i + 1, G] for i in range(1, 10000)], [[10000, G]])),   # 약 10조
    ("int 초과", (5000, [[i, i + 1, G] for i in range(1, 5000)], [[1, G]])),   # 출발지에서 충전
    ("int 초과/경계-초과", (4, [[1, 2, G], [2, 4, G], [1, 3, G], [3, 4, G]], [[2, G], [3, G - 1]])),
]
for (n, m, wmax, k, tmax, conn) in [(10, 15, 20, 2, 10, True), (100, 200, 1000, 5, 1000, True), (1000, 3000, G, 30, G, True),
                                    (5000, 10000, 100, 1, 50, True), (10000, 30000, G, 100, G, True), (10000, 9000, 1000, 500, 100, False),
                                    (3000, 3000, 10, 3000, 10, True)]:
    H.append(("무작위", rand_case(rnd, n, m, wmax, k, tmax, conn)))
H.append(("최대/int 초과", rand_case(rnd, 10000, 30000, G, 10000, G, True)))

meta = {"title": "충전 경유 경로", "tags": ["다익스트라", "그래프 + 상태", "오버플로 주의"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "long long", "name": "solution",
                      "params": [{"name": "n", "type": "int"}, {"name": "roads", "type": "vector<vector<int>>"},
                                 {"name": "chargers", "type": "vector<vector<int>>"}]}}

statement = r'''
## 문제 설명

배터리가 거의 떨어진 전기 택시가 1번 교차로에서 `n`번 교차로까지 가려고 합니다. 교차로에는 1번부터 `n`번까지 번호가 붙어 있습니다.

도로 정보 `roads`의 각 원소 `[a, b, w]`는 a번과 b번 교차로를 잇는 **양방향** 도로이며, 지나가는 데 `w`분이 걸립니다.

충전소 정보 `chargers`의 각 원소 `[v, t]`는 v번 교차로에 충전소가 있고, 그곳에서 충전하는 데 `t`분이 걸린다는 뜻입니다.

- 택시는 `n`번 교차로에서 운행을 끝내기 전에 충전소 중 한 곳에서 **반드시 한 번** 충전해야 합니다.
- 1번 교차로나 `n`번 교차로에 있는 충전소도 이용할 수 있습니다. (`n`번 교차로에 도착해서 충전하고 끝내도 됩니다)
- 같은 교차로나 도로를 여러 번 지나가도 됩니다.

충전하고 `n`번 교차로에서 운행을 끝내기까지 걸리는 **가장 짧은 시간**(분, 충전 시간 포함)을 return 하도록 solution 함수를 완성해 주세요. 불가능하다면 -1을 return 합니다.

## 제한사항

- 2 ≤ `n` ≤ 10,000
- 0 ≤ `roads`의 길이 ≤ 30,000
  - `roads`의 원소는 `[a, b, w]` 형태이며, 1 ≤ a, b ≤ `n`, a ≠ b, 1 ≤ `w` ≤ 1,000,000,000 입니다.
  - 두 교차로를 잇는 도로가 여러 개일 수 있습니다.
- 0 ≤ `chargers`의 길이 ≤ `n`
  - `chargers`의 원소는 `[v, t]` 형태이며, 1 ≤ v ≤ `n`, 1 ≤ `t` ≤ 1,000,000,000 입니다.
  - 한 교차로에 충전소는 많아야 하나입니다.

## 입출력 예

| n | roads | chargers | result |
|---|---|---|---|
| 4 | [[1, 2, 3], [2, 4, 3], [1, 3, 1], [3, 4, 1]] | [[2, 1], [3, 10]] | 7 |
| 3 | [[1, 2, 5]] | [[2, 1]] | -1 |
| 3 | [[1, 2, 4], [2, 3, 4], [1, 3, 10]] | [[1, 3], [3, 2]] | 10 |

## 입출력 예 설명

**입출력 예 #1**

- 충전하지 않는다면 1 → 3 → 4로 2분 만에 갈 수 있지만, 반드시 충전해야 합니다.
- 2번 교차로에서 충전하면 3 + 1 + 3 = 7분, 3번 교차로에서 충전하면 1 + 10 + 1 = 12분입니다. 가장 짧은 시간은 7분입니다.

**입출력 예 #2**

- 3번 교차로로 가는 도로가 없으므로 -1을 return 합니다.

**입출력 예 #3**

- 1번 교차로에서 충전하면 3 + 8 = 11분, 1 → 2 → 3으로 8분 만에 도착해서 3번 교차로에서 충전하면 8 + 2 = 10분입니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

long long solution(int n, vector<vector<int>> roads, vector<vector<int>> chargers) {
    vector<vector<pair<int, int>>> adj(n + 1);
    for (auto& r : roads) {
        adj[r[0]].push_back({r[1], r[2]});
        adj[r[1]].push_back({r[0], r[2]});
    }
    vector<long long> chargeTime(n + 1, -1);
    for (auto& c : chargers) chargeTime[c[0]] = c[1];

    // dist[v][s]: v번 교차로에 충전 상태 s(0: 아직, 1: 충전함)로 있을 때의 최소 시간
    const long long INF = LLONG_MAX;
    vector<array<long long, 2>> dist(n + 1, {INF, INF});
    priority_queue<tuple<long long, int, int>, vector<tuple<long long, int, int>>, greater<>> pq;
    dist[1][0] = 0;
    pq.push({0, 1, 0});
    while (!pq.empty()) {
        auto [d, u, s] = pq.top(); pq.pop();
        if (d > dist[u][s]) continue;
        if (u == n && s == 1) return d;
        if (s == 0 && chargeTime[u] >= 0 && d + chargeTime[u] < dist[u][1]) {  // 여기서 충전
            dist[u][1] = d + chargeTime[u];
            pq.push({dist[u][1], u, 1});
        }
        for (auto [v, w] : adj[u]) {
            if (d + w < dist[v][s]) {  // 거리 합은 int를 넘을 수 있다
                dist[v][s] = d + w;
                pq.push({dist[v][s], v, s});
            }
        }
    }
    return -1;
}
'''

if __name__ == "__main__":
    ex, hid = build_labeled(SET, PID, meta, statement, solution, fast, brute, examples, H, stress, stress_n=5000,
                            brute_limit=lambda a: a[0] <= 120, validate=validate)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [c["output"] for c in hid])

import heapq, random
from common import build

SET, PID = "mobility-2", "fast-pass"

def fast(n, roads, k):
    adj = [[] for _ in range(n + 1)]
    for a, b, t in roads:
        adj[a].append((b, t)); adj[b].append((a, t))
    INF = float("inf")
    dist = [[INF] * (k + 1) for _ in range(n + 1)]
    dist[1][0] = 0
    pq = [(0, 1, 0)]
    while pq:
        d, u, used = heapq.heappop(pq)
        if d > dist[u][used]: continue
        for v, t in adj[u]:
            if d + t < dist[v][used]:
                dist[v][used] = d + t; heapq.heappush(pq, (d + t, v, used))
            if used < k and d + t // 2 < dist[v][used + 1]:
                dist[v][used + 1] = d + t // 2; heapq.heappush(pq, (d + t // 2, v, used + 1))
    ans = min(dist[n])
    return -1 if ans == INF else ans

def brute(n, roads, k):
    # (k+1)층 그래프에서 벨만-포드
    INF = float("inf")
    d = {(v, j): INF for v in range(1, n + 1) for j in range(k + 1)}
    d[(1, 0)] = 0
    edges = []
    for a, b, t in roads:
        for x, y in ((a, b), (b, a)):
            for j in range(k + 1):
                edges.append(((x, j), (y, j), t))
                if j < k: edges.append(((x, j), (y, j + 1), t // 2))
    for _ in range(n * (k + 1)):
        changed = False
        for u, v, w in edges:
            if d[u] + w < d[v]: d[v] = d[u] + w; changed = True
        if not changed: break
    ans = min(d[(n, j)] for j in range(k + 1))
    return -1 if ans == INF else ans

def rand_graph(rnd, n, m, connected=True, tmax=10000):
    roads = []
    if connected:
        order = list(range(2, n + 1)); rnd.shuffle(order)
        seen = [1]
        for v in order:
            u = rnd.choice(seen); roads.append([u, v, 2 * rnd.randint(1, tmax // 2)]); seen.append(v)
    while len(roads) < m:
        a, b = rnd.randint(1, n), rnd.randint(1, n)
        if a != b: roads.append([a, b, 2 * rnd.randint(1, tmax // 2)])
    rnd.shuffle(roads)
    return roads

def stress(rnd):
    n = rnd.randint(2, 7)
    m = rnd.randint(1, 10)
    return (n, rand_graph(rnd, n, m, rnd.random() < 0.7, 40), rnd.randint(0, 3))

examples = [
    (4, [[1, 2, 10], [2, 4, 10], [1, 3, 4], [3, 4, 30]], 1),
    (4, [[1, 2, 10], [2, 4, 10], [1, 3, 4], [3, 4, 30]], 0),
    (3, [[1, 2, 6]], 2),
]
rnd = random.Random(31)
hidden = list(examples)
hidden += [
    (2, [[1, 2, 2]], 0), (2, [[1, 2, 2]], 5), (2, [[1, 2, 10000], [2, 1, 4]], 1),
    (3, [[1, 2, 100], [2, 3, 100], [1, 3, 150]], 1),
    (3, [[1, 2, 100], [2, 3, 100], [1, 3, 150]], 2),
    (5, [[1, 2, 2], [2, 3, 2], [3, 4, 2], [4, 5, 2], [1, 5, 9998]], 1),
    (5, [[1, 2, 2], [2, 3, 2], [3, 4, 2], [4, 5, 2], [1, 5, 10]], 1),
    (6, [[1, 2, 8], [2, 3, 8], [4, 5, 8], [5, 6, 8]], 5),
]
# 긴 일직선: 최대 거리 근처 (int 범위 확인)
line_n = 10000
hidden.append((line_n, [[i, i + 1, 10000] for i in range(1, line_n)], 0))
hidden.append((line_n, [[i, i + 1, 10000] for i in range(1, line_n)], 5))
for (n, m, k) in [(10, 20, 1), (50, 120, 2), (300, 1000, 3), (1000, 5000, 5), (5000, 20000, 2),
                  (10000, 50000, 5), (10000, 50000, 0), (10000, 12000, 4)]:
    hidden.append((n, rand_graph(rnd, n, m), k))
g = rand_graph(rnd, 8000, 40000)
hidden.append((10000, g, 3))  # 10000번은 고립 → -1

# 흔한 오답(그리디/칸 방문 체크)을 걸러 내는 케이스 (extra_search.py로 찾음)
import json as _json
for _c in _json.load(open(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "extra.json")))["fp"]:
    hidden.append(tuple(_c))

meta = {"title": "고속 패스", "tags": ["다익스트라", "상태 공간 탐색"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "int", "name": "solution",
                      "params": [{"name": "n", "type": "int"}, {"name": "roads", "type": "vector<vector<int>>"},
                                 {"name": "k", "type": "int"}]}}

statement = r'''
## 문제 설명

어느 도시에는 1번부터 `n`번까지 번호가 붙은 교차로와 교차로를 잇는 양방향 도로들이 있습니다. 택시가 1번 교차로에서 손님을 태워 `n`번 교차로까지 가려고 합니다.

택시 회사는 **고속 패스** `k`장을 가지고 있습니다. 도로 하나를 지날 때 고속 패스 1장을 쓰면 그 도로를 지나는 시간이 **절반**으로 줄어듭니다.

- 도로 하나에는 패스를 1장까지만 쓸 수 있습니다.
- 같은 도로를 여러 번 지나갈 수 있으며, 그때마다 패스를 쓸지 정할 수 있습니다.
- 패스를 모두 쓰지 않아도 됩니다.

도로 정보 `roads`의 각 원소 `[a, b, t]`는 a번과 b번 교차로를 잇는 도로를 지나는 데 `t`분이 걸린다는 뜻입니다.

1번 교차로에서 `n`번 교차로까지 가는 **가장 짧은 시간**(분)을 return 하도록 solution 함수를 완성해 주세요. 갈 수 없다면 -1을 return 합니다.

## 제한사항

- 2 ≤ `n` ≤ 10,000
- 1 ≤ `roads`의 길이 ≤ 50,000
  - `roads`의 원소는 `[a, b, t]` 형태입니다.
  - 1 ≤ a, b ≤ `n`, a ≠ b
  - `t`는 2 이상 10,000 이하의 **짝수**입니다.
  - 같은 두 교차로를 잇는 도로가 여러 개 있을 수 있습니다.
- 0 ≤ `k` ≤ 5

## 입출력 예

| n | roads | k | result |
|---|---|---|---|
| 4 | [[1, 2, 10], [2, 4, 10], [1, 3, 4], [3, 4, 30]] | 1 | 15 |
| 4 | [[1, 2, 10], [2, 4, 10], [1, 3, 4], [3, 4, 30]] | 0 | 20 |
| 3 | [[1, 2, 6]] | 2 | -1 |

## 입출력 예 설명

**입출력 예 #1**

- 1 → 2 → 4로 가면서 10분 도로 하나에 패스를 쓰면 10 + 5 = 15분입니다.
- 1 → 3 → 4로 가면서 30분 도로에 패스를 쓰면 4 + 15 = 19분입니다.
- 가장 짧은 시간은 15분입니다.

**입출력 예 #2**

- 패스가 없으므로 1 → 2 → 4의 20분이 가장 짧습니다.

**입출력 예 #3**

- 3번 교차로로 가는 도로가 없으므로 -1을 return 합니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

int solution(int n, vector<vector<int>> roads, int k) {
    vector<vector<pair<int, int>>> adj(n + 1);
    for (auto& r : roads) {
        adj[r[0]].push_back({r[1], r[2]});
        adj[r[1]].push_back({r[0], r[2]});
    }
    const long long INF = LLONG_MAX;
    // dist[v][j]: 패스를 j장 써서 v에 도착하는 최소 시간
    vector<vector<long long>> dist(n + 1, vector<long long>(k + 1, INF));
    priority_queue<tuple<long long, int, int>, vector<tuple<long long, int, int>>, greater<>> pq;
    dist[1][0] = 0;
    pq.push({0, 1, 0});
    while (!pq.empty()) {
        auto [d, u, used] = pq.top(); pq.pop();
        if (d > dist[u][used]) continue;
        for (auto [v, t] : adj[u]) {
            if (d + t < dist[v][used]) {
                dist[v][used] = d + t;
                pq.push({d + t, v, used});
            }
            if (used < k && d + t / 2 < dist[v][used + 1]) {
                dist[v][used + 1] = d + t / 2;
                pq.push({d + t / 2, v, used + 1});
            }
        }
    }
    long long ans = *min_element(dist[n].begin(), dist[n].end());
    return ans == INF ? -1 : (int)ans;
}
'''

if __name__ == "__main__":
    ex, hid = build(SET, PID, meta, statement, solution, fast, brute, examples, hidden, stress, stress_n=3000,
                    brute_limit=lambda a: len(a[1]) * (a[2] + 1) * a[0] <= 200000)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [c["output"] for c in hid])

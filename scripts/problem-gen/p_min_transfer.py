import random
from collections import deque, defaultdict
from common import build

SET, PID = "mobility-4", "min-transfer"

def fast(routes, source, target):
    if source == target: return 0
    by_stop = defaultdict(list)
    for i, r in enumerate(routes):
        for s in r: by_stop[s].append(i)
    used_route = [False] * len(routes)
    seen_stop = {source}
    q = deque([(source, 0)])
    while q:
        s, d = q.popleft()
        for ri in by_stop[s]:
            if used_route[ri]: continue
            used_route[ri] = True
            for s2 in routes[ri]:
                if s2 == target: return d + 1
                if s2 not in seen_stop:
                    seen_stop.add(s2); q.append((s2, d + 1))
    return -1

def brute(routes, source, target):
    # 정류장 그래프: 같은 노선의 모든 정류장 쌍을 잇고 BFS
    adj = defaultdict(set)
    for r in routes:
        for a in r:
            for b in r:
                if a != b: adj[a].add(b)
    dist = {source: 0}
    q = deque([source])
    while q:
        u = q.popleft()
        for v in adj[u]:
            if v not in dist: dist[v] = dist[u] + 1; q.append(v)
    return dist.get(target, -1)

def rand_routes(rnd, nr, maxlen, nstops):
    out = []
    for _ in range(nr):
        L = rnd.randint(1, maxlen)
        out.append(rnd.sample(range(1, nstops + 1), min(L, nstops)))
    return out

def stress(rnd):
    nstops = rnd.randint(1, 12)
    routes = rand_routes(rnd, rnd.randint(1, 5), 5, nstops)
    return (routes, rnd.randint(1, nstops), rnd.randint(1, nstops))

examples = [
    ([[1, 2, 7], [3, 6, 7]], 1, 6),
    ([[7, 12], [4, 5, 15], [6], [15, 19], [9, 12, 13]], 15, 12),
    ([[1, 2, 3]], 2, 2),
]
rnd = random.Random(402)
hidden = list(examples)
hidden += [
    ([[1]], 1, 1),
    ([[1, 2]], 1, 3),
    ([[1, 2], [3, 4]], 1, 4),
    ([[1, 2], [2, 3], [3, 4], [4, 5], [5, 6]], 6, 1),
    ([[1, 2], [2, 3], [3, 4], [4, 5], [5, 6], [1, 6]], 1, 5),
    ([[5, 1000000], [1000000, 999999]], 5, 999999),
    ([[1, 2, 3], [3, 2, 1], [2, 9]], 1, 9),
]
# 사슬 모양: 노선 500개를 차례로 갈아타야 하는 경우
hidden.append(([[i, i + 1] for i in range(1, 501)], 1, 501))
# 아주 긴 노선 (정류장 쌍을 모두 잇는 풀이는 시간·메모리 초과): 노선 2개, 각 5만 정류장
a = list(range(1, 50001)); b = list(range(50000, 99998))   # 합계 99,998개
rnd.shuffle(a); rnd.shuffle(b)
hidden.append(([a, b], 1, 99997))
hidden.append(([a, b, [99997, 100000]], 2, 100000))
# 노선 하나에 10만 정류장 (한 번에 도착), 노선 4개 × 2만5천 정류장이 차례로 이어진 경우
one = list(range(1, 100001)); rnd.shuffle(one)
hidden.append(([one], one[123], one[98765]))
quad = [list(range(i * 25000 + 1, (i + 1) * 25000 + 2))[:25000] for i in range(4)]
for i in range(3): quad[i][-1] = quad[i + 1][0]      # 이웃 노선과 정류장 하나를 공유
for q in quad: rnd.shuffle(q)
hidden.append((quad, quad[0][0] if quad[0][0] != quad[1][0] else quad[0][1], 100000 - 3))
for (nr, maxlen, nstops) in [(10, 5, 30), (50, 20, 300), (200, 100, 5000), (500, 200, 30000), (500, 200, 1000000), (300, 300, 5000)]:
    routes = rand_routes(rnd, nr, maxlen, nstops)
    stops = [s for r in routes for s in r]
    hidden.append((routes, rnd.choice(stops), rnd.choice(stops)))
    hidden.append((routes, rnd.choice(stops), rnd.randint(1, nstops)))
for _c in hidden:
    assert 1 <= len(_c[0]) <= 500 and sum(len(r) for r in _c[0]) <= 100000

meta = {"title": "최소 환승", "tags": ["BFS", "그래프"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "int", "name": "solution",
                      "params": [{"name": "routes", "type": "vector<vector<int>>"}, {"name": "source", "type": "int"},
                                 {"name": "target", "type": "int"}]}}

statement = r'''
## 문제 설명

어느 도시의 버스 노선 정보가 2차원 정수 배열 `routes`로 주어집니다. `routes[i]`는 i번 노선이 지나는 정류장 번호들입니다.

- 같은 노선에 있는 정류장끼리는 그 노선 버스 한 대로 오갈 수 있습니다.
- 다른 노선으로 갈아타려면, 두 노선이 함께 지나는 정류장에서 내려 다시 타야 합니다.

`source`번 정류장에서 출발해 `target`번 정류장까지 갈 때 **타야 하는 버스 수의 최솟값**을 return 하도록 solution 함수를 완성해 주세요. 버스를 타고 내리는 데 걸리는 시간은 생각하지 않습니다.

- `source`와 `target`이 같으면 0을 return 합니다.
- 갈 수 없다면 -1을 return 합니다.

## 제한사항

- 1 ≤ `routes`의 길이 ≤ 500
- 1 ≤ `routes[i]`의 길이, 모든 `routes[i]`의 길이의 합 ≤ 100,000
- 1 ≤ 정류장 번호 ≤ 1,000,000
- 한 노선 안의 정류장 번호는 서로 다릅니다.
- 1 ≤ `source`, `target` ≤ 1,000,000 (`routes`에 없는 정류장일 수도 있습니다)

## 입출력 예

| routes | source | target | result |
|---|---|---|---|
| [[1, 2, 7], [3, 6, 7]] | 1 | 6 | 2 |
| [[7, 12], [4, 5, 15], [6], [15, 19], [9, 12, 13]] | 15 | 12 | -1 |
| [[1, 2, 3]] | 2 | 2 | 0 |

## 입출력 예 설명

**입출력 예 #1**

- 1번 정류장에서 0번 노선을 타고 7번 정류장에서 내린 뒤, 1번 노선으로 갈아타 6번 정류장까지 갑니다. 버스 2대를 탑니다.

**입출력 예 #2**

- 15번 정류장에서 갈 수 있는 정류장은 4, 5, 19번뿐이라 12번 정류장에 갈 수 없습니다.

**입출력 예 #3**

- 출발 정류장이 곧 도착 정류장이므로 0을 return 합니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

int solution(vector<vector<int>> routes, int source, int target) {
    if (source == target) return 0;
    // 정류장 → 지나는 노선 목록. 노선 단위로 BFS (각 노선은 한 번만 펼친다)
    unordered_map<int, vector<int>> byStop;
    for (int i = 0; i < (int)routes.size(); i++)
        for (int s : routes[i]) byStop[s].push_back(i);
    vector<bool> usedRoute(routes.size(), false);
    unordered_set<int> seen = {source};
    queue<pair<int, int>> q;
    q.push({source, 0});
    while (!q.empty()) {
        auto [s, d] = q.front(); q.pop();
        auto it = byStop.find(s);
        if (it == byStop.end()) continue;
        for (int r : it->second) {
            if (usedRoute[r]) continue;
            usedRoute[r] = true;
            for (int s2 : routes[r]) {
                if (s2 == target) return d + 1;
                if (seen.insert(s2).second) q.push({s2, d + 1});
            }
        }
    }
    return -1;
}
'''

if __name__ == "__main__":
    ex, hid = build(SET, PID, meta, statement, solution, fast, brute, examples, hidden, stress, stress_n=4000,
                    brute_limit=lambda a: sum(len(r) ** 2 for r in a[0]) <= 2_000_000)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [c["output"] for c in hid])

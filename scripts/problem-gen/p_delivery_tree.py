import random
from collections import deque
from common import build

SET, PID = "mobility-7", "delivery-tree"

def fast(n, edges, deliveries):
    adj = [[] for _ in range(n + 1)]
    for a, b in edges: adj[a].append(b); adj[b].append(a)
    parent = [0] * (n + 1); depth = [0] * (n + 1); order = []
    seen = [False] * (n + 1); seen[1] = True; st = [1]
    while st:
        u = st.pop(); order.append(u)
        for v in adj[u]:
            if not seen[v]: seen[v] = True; parent[v] = u; depth[v] = depth[u] + 1; st.append(v)
    need = [False] * (n + 1)
    for d in deliveries: need[d] = True
    # 자식 → 부모 순으로: 서브트리에 배달지가 있으면 그 간선은 지나야 한다
    edges_used = 0
    for u in reversed(order):
        if u != 1 and need[u]:
            edges_used += 1; need[parent[u]] = True
    far = max((depth[d] for d in deliveries), default=0)
    return 2 * edges_used - far

def brute(n, edges, deliveries):
    # (현재 노드, 방문한 배달지 집합) 상태 BFS
    adj = [[] for _ in range(n + 1)]
    for a, b in edges: adj[a].append(b); adj[b].append(a)
    idx = {d: i for i, d in enumerate(deliveries)}
    full = (1 << len(deliveries)) - 1
    m0 = (1 << idx[1]) if 1 in idx else 0
    seen = {(1, m0)}; q = deque([(1, m0, 0)])
    while q:
        u, mask, d = q.popleft()
        if mask == full: return d
        for v in adj[u]:
            nm = mask | (1 << idx[v]) if v in idx else mask
            if (v, nm) not in seen: seen.add((v, nm)); q.append((v, nm, d + 1))
    return -1

def rand_tree(rnd, n, shape="rand"):
    edges = []
    for v in range(2, n + 1):
        if shape == "line": p = v - 1
        elif shape == "star": p = 1
        elif shape == "deep": p = rnd.randint(max(1, v - 3), v - 1)
        else: p = rnd.randint(1, v - 1)
        edges.append([p, v])
    perm = list(range(2, n + 1)); rnd.shuffle(perm); mp = {1: 1}
    for i, v in enumerate(range(2, n + 1)): mp[v] = perm[i]
    edges = [[mp[a], mp[b]] if rnd.random() < 0.5 else [mp[b], mp[a]] for a, b in edges]
    rnd.shuffle(edges)
    return edges

def stress(rnd):
    n = rnd.randint(1, 9)
    k = rnd.randint(0, min(n, 6))
    return (n, rand_tree(rnd, n), rnd.sample(range(1, n + 1), k))

examples = [
    (6, [[1, 2], [1, 3], [2, 4], [2, 5], [3, 6]], [4, 6]),
    (6, [[1, 2], [1, 3], [2, 4], [2, 5], [3, 6]], [5, 4, 6]),
    (3, [[2, 1], [3, 2]], [1]),
]
rnd = random.Random(703)
hidden = list(examples)
hidden += [
    (1, [], []), (1, [], [1]), (2, [[1, 2]], [2]), (2, [[2, 1]], []),
    (5, [[1, 2], [2, 3], [3, 4], [4, 5]], [3, 5]),
    (5, [[1, 2], [1, 3], [1, 4], [1, 5]], [2, 3, 4, 5]),
    (7, [[1, 2], [2, 3], [3, 4], [1, 5], [5, 6], [6, 7]], [4, 7]),
    (7, [[1, 2], [2, 3], [3, 4], [1, 5], [5, 6], [6, 7]], [2, 7]),
]
n = 10000
hidden.append((n, [[i, i + 1] for i in range(1, n)], [n]))        # 한 줄로 이어진 1만 개
hidden.append((n, [[i, i + 1] for i in range(1, n)], [2, n // 2]))
for (n, shape, k) in [(10, "rand", 3), (100, "rand", 10), (1000, "rand", 50), (10000, "rand", 100), (10000, "star", 5000),
                      (10000, "deep", 30), (10000, "rand", 10000), (10000, "line", 3), (5000, "deep", 2500)]:
    hidden.append((n, rand_tree(rnd, n, shape), rnd.sample(range(1, n + 1), k)))
for _c in hidden:
    n, e, d = _c
    assert 1 <= n <= 10000 and len(e) == n - 1 and len(set(d)) == len(d) and all(1 <= x <= n for x in d)

meta = {"title": "배달 트리", "tags": ["DFS", "트리"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "int", "name": "solution",
                      "params": [{"name": "n", "type": "int"}, {"name": "edges", "type": "vector<vector<int>>"},
                                 {"name": "deliveries", "type": "vector<int>"}]}}

statement = r'''
## 문제 설명

어느 신도시의 골목길은 1번부터 `n`번까지의 교차로와, 교차로를 잇는 `n - 1`개의 양방향 길로 이루어져 있습니다. 모든 교차로는 서로 이어져 있으며, 어떤 두 교차로 사이의 길은 **한 가지뿐**입니다. (트리 구조입니다)

길 정보 `edges`의 각 원소 `[a, b]`는 a번과 b번 교차로가 길 하나로 이어져 있다는 뜻입니다.

배달 기사가 1번 교차로의 물류 센터에서 출발해, 배달할 교차로 목록 `deliveries`에 있는 교차로를 **모두** 들르려고 합니다. 길 하나를 지날 때마다 이동 횟수가 1 늘어납니다. 순서는 자유이며, 마지막 배달을 마친 곳에서 끝나고 물류 센터로 돌아오지 않아도 됩니다.

모든 배달지를 들르는 **최소 이동 횟수**를 return 하도록 solution 함수를 완성해 주세요.

## 제한사항

- 1 ≤ `n` ≤ 10,000
- `edges`의 길이는 `n - 1`이며, 원소는 `[a, b]` 형태입니다. (1 ≤ a, b ≤ `n`, a ≠ b)
- 0 ≤ `deliveries`의 길이 ≤ `n`
  - `deliveries`의 원소는 1 이상 `n` 이하이며, 서로 다릅니다. 1번 교차로가 포함될 수도 있습니다.

## 입출력 예

| n | edges | deliveries | result |
|---|---|---|---|
| 6 | [[1, 2], [1, 3], [2, 4], [2, 5], [3, 6]] | [4, 6] | 6 |
| 6 | [[1, 2], [1, 3], [2, 4], [2, 5], [3, 6]] | [5, 4, 6] | 8 |
| 3 | [[2, 1], [3, 2]] | [1] | 0 |

## 입출력 예 설명

**입출력 예 #1**

- 1 → 2 → 4로 가서 배달하고, 4 → 2 → 1 → 3 → 6으로 가서 배달합니다. 모두 6번입니다.

**입출력 예 #2**

- 1 → 2 → 5 → 2 → 4 → 2 → 1 → 3 → 6 순서로 가면 8번입니다.
- 6번을 먼저 들르면 1 → 3 → 6 → 3 → 1 → 2 → 4 → 2 → 5로 역시 8번이며, 더 적게 갈 수는 없습니다.

**입출력 예 #3**

- 배달지가 출발지인 1번 교차로뿐이므로 움직이지 않아도 됩니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

int solution(int n, vector<vector<int>> edges, vector<int> deliveries) {
    vector<vector<int>> adj(n + 1);
    for (auto& e : edges) { adj[e[0]].push_back(e[1]); adj[e[1]].push_back(e[0]); }
    // 1번에서 DFS (스택 사용): 부모, 깊이, 방문 순서
    vector<int> parent(n + 1, 0), depth(n + 1, 0), order;
    vector<bool> seen(n + 1, false);
    stack<int> st;
    st.push(1);
    seen[1] = true;
    while (!st.empty()) {
        int u = st.top(); st.pop();
        order.push_back(u);
        for (int v : adj[u])
            if (!seen[v]) { seen[v] = true; parent[v] = u; depth[v] = depth[u] + 1; st.push(v); }
    }
    vector<bool> need(n + 1, false);
    for (int d : deliveries) need[d] = true;
    // 서브트리에 배달지가 있는 간선은 반드시 지난다. 마지막 배달지에서 끝나므로
    // (지나야 하는 간선 수) × 2 에서 가장 깊은 배달지까지의 거리를 뺀다.
    int used = 0;
    for (int i = n - 1; i >= 0; i--) {
        int u = order[i];
        if (u != 1 && need[u]) { used++; need[parent[u]] = true; }
    }
    int far = 0;
    for (int d : deliveries) far = max(far, depth[d]);
    return 2 * used - far;
}
'''

if __name__ == "__main__":
    ex, hid = build(SET, PID, meta, statement, solution, fast, brute, examples, hidden, stress, stress_n=5000,
                    brute_limit=lambda a: len(a[2]) <= 10 and a[0] * (1 << len(a[2])) <= 200000)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [c["output"] for c in hid])

import random
from common import build

SET, PID = "mobility-7", "road-closure"

def fast(n, roads, closed):
    shut = set(closed)
    adj = [[] for _ in range(n + 1)]
    for i, (a, b) in enumerate(roads, start=1):
        if i not in shut: adj[a].append(b); adj[b].append(a)
    seen = [False] * (n + 1); seen[1] = True; st = [1]
    while st:
        u = st.pop()
        for v in adj[u]:
            if not seen[v]: seen[v] = True; st.append(v)
    return [v for v in range(1, n + 1) if not seen[v]]

def brute(n, roads, closed):
    p = list(range(n + 1))
    def f(x):
        while p[x] != x: x = p[x]
        return x
    for i, (a, b) in enumerate(roads, start=1):
        if i in closed: continue
        p[f(a)] = f(b)
    return [v for v in range(1, n + 1) if f(v) != f(1)]

def rand_case(rnd, n, m, pclose):
    roads = []
    order = list(range(2, n + 1)); rnd.shuffle(order); seen = [1]
    for v in order:
        if len(roads) >= m: break
        roads.append([rnd.choice(seen), v]); seen.append(v)
    while len(roads) < m:
        a, b = rnd.randint(1, n), rnd.randint(1, n)
        if a != b: roads.append([a, b])
    rnd.shuffle(roads)
    closed = [i for i in range(1, len(roads) + 1) if rnd.random() < pclose]
    rnd.shuffle(closed)
    return (n, roads, closed)

def stress(rnd):
    n = rnd.randint(1, 8)
    m = rnd.randint(1, 10) if n > 1 else 0
    roads = []
    for _ in range(m):
        a, b = rnd.randint(1, n), rnd.randint(1, n)
        if a != b: roads.append([a, b])
    closed = [i for i in range(1, len(roads) + 1) if rnd.random() < 0.4]
    return (n, roads, closed)

examples = [
    (5, [[1, 2], [2, 3], [3, 4], [1, 5]], [3]),
    (4, [[1, 2], [1, 2], [3, 4]], [1]),
    (3, [[1, 2], [2, 3]], []),
]
rnd = random.Random(701)
hidden = list(examples)
hidden += [
    (1, [], []), (2, [], []), (2, [[2, 1]], [1]), (2, [[2, 1]], []),
    (4, [[1, 2], [2, 3], [3, 4], [4, 1]], [1, 3]),
    (4, [[1, 2], [2, 3], [3, 4], [4, 1]], [2, 4]),
    (5, [[1, 2], [2, 3], [3, 4], [4, 5]], [4]),
]
n = 10000
hidden.append((n, [[i, i + 1] for i in range(1, n)], []))                 # 한 줄로 이어진 1만 개 (깊은 탐색)
hidden.append((n, [[i, i + 1] for i in range(1, n)], [n - 1]))
hidden.append((n, [[i, i + 1] for i in range(1, n)], [1]))
for (n, m, pc) in [(10, 15, 0.3), (100, 150, 0.4), (1000, 1500, 0.3), (5000, 10000, 0.5), (10000, 50000, 0.6),
                   (10000, 12000, 0.2), (10000, 9999, 0.01), (10000, 30000, 0.9)]:
    hidden.append(rand_case(rnd, n, m, pc))
for _c in hidden:
    n, roads, closed = _c
    assert 1 <= n <= 10000 and len(roads) <= 50000 and all(1 <= a <= n and 1 <= b <= n and a != b for a, b in roads)
    assert len(set(closed)) == len(closed) and all(1 <= c <= len(roads) for c in closed)

meta = {"title": "통제된 도로", "tags": ["DFS", "그래프"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "vector<int>", "name": "solution",
                      "params": [{"name": "n", "type": "int"}, {"name": "roads", "type": "vector<vector<int>>"},
                                 {"name": "closed", "type": "vector<int>"}]}}

statement = r'''
## 문제 설명

어느 도시에는 1번부터 `n`번까지 번호가 붙은 교차로가 있고, 교차로를 잇는 양방향 도로들이 있습니다. 도로 정보 `roads`의 `i`번째 원소 `[a, b]`는 **`i`번 도로**가 a번과 b번 교차로를 잇는다는 뜻입니다. 도로 번호는 **1번부터** 셉니다.

오늘은 공사 때문에 일부 도로가 통제됩니다. 통제된 도로 번호 목록 `closed`가 주어집니다. 통제된 도로는 지나갈 수 없습니다.

차량 기지가 있는 1번 교차로에서 출발해 **갈 수 없는** 교차로 번호를 **작은 순서대로** 배열에 담아 return 하도록 solution 함수를 완성해 주세요. 모든 교차로에 갈 수 있다면 빈 배열을 return 합니다.

## 제한사항

- 1 ≤ `n` ≤ 10,000
- 0 ≤ `roads`의 길이 ≤ 50,000
  - `roads`의 원소는 `[a, b]` 형태이며, 1 ≤ a, b ≤ `n`, a ≠ b 입니다.
  - 같은 두 교차로를 잇는 도로가 여러 개 있을 수 있습니다.
- 0 ≤ `closed`의 길이 ≤ `roads`의 길이
  - `closed`의 원소는 1 이상 `roads`의 길이 이하이며, 서로 다릅니다.

## 입출력 예

| n | roads | closed | result |
|---|---|---|---|
| 5 | [[1, 2], [2, 3], [3, 4], [1, 5]] | [3] | [4] |
| 4 | [[1, 2], [1, 2], [3, 4]] | [1] | [3, 4] |
| 3 | [[1, 2], [2, 3]] | [] | [] |

## 입출력 예 설명

**입출력 예 #1**

- 3번 도로 [3, 4]가 통제되어 4번 교차로에 갈 수 없습니다.

**입출력 예 #2**

- 1번 도로가 통제되어도 2번 도로로 1번과 2번 교차로가 이어져 있습니다.
- 3번, 4번 교차로는 처음부터 1번 교차로와 이어져 있지 않습니다.

**입출력 예 #3**

- 통제된 도로가 없고 모든 교차로에 갈 수 있으므로 빈 배열을 return 합니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

vector<int> solution(int n, vector<vector<int>> roads, vector<int> closed) {
    vector<bool> shut(roads.size() + 1, false);
    for (int c : closed) shut[c] = true;  // 도로 번호는 1부터
    vector<vector<int>> adj(n + 1);
    for (int i = 0; i < (int)roads.size(); i++) {
        if (shut[i + 1]) continue;
        adj[roads[i][0]].push_back(roads[i][1]);
        adj[roads[i][1]].push_back(roads[i][0]);
    }
    vector<bool> seen(n + 1, false);
    stack<int> st;
    st.push(1);
    seen[1] = true;
    while (!st.empty()) {
        int u = st.top(); st.pop();
        for (int v : adj[u])
            if (!seen[v]) { seen[v] = true; st.push(v); }
    }
    vector<int> answer;
    for (int v = 1; v <= n; v++)
        if (!seen[v]) answer.push_back(v);
    return answer;
}
'''

if __name__ == "__main__":
    ex, hid = build(SET, PID, meta, statement, solution, fast, brute, examples, hidden, stress, stress_n=4000,
                    brute_limit=lambda a: len(a[1]) <= 2000)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [str(c["output"])[:24] for c in hid[3:]])

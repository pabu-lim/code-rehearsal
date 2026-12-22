import itertools, random
from common import build

SET, PID = "mobility-3", "charger-cable"

class DSU:
    def __init__(self, n): self.p = list(range(n + 1))
    def find(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]; x = self.p[x]
        return x
    def union(self, a, b):
        a, b = self.find(a), self.find(b)
        if a == b: return False
        self.p[a] = b; return True

def fast(n, links, costs):
    d = DSU(n); comps = n
    for a, b in links:
        if d.union(a, b): comps -= 1
    total = 0
    for a, b, c in sorted(costs, key=lambda x: x[2]):
        if d.union(a, b):
            total += c; comps -= 1
    return total if comps == 1 else -1

def brute(n, links, costs):
    # 후보 케이블의 모든 부분집합을 시도
    best = -1
    for r in range(len(costs) + 1):
        for sub in itertools.combinations(costs, r):
            adj = {i: [] for i in range(1, n + 1)}
            for a, b in list(links) + [(x[0], x[1]) for x in sub]:
                adj[a].append(b); adj[b].append(a)
            seen, st = {1}, [1]
            while st:
                u = st.pop()
                for v in adj[u]:
                    if v not in seen: seen.add(v); st.append(v)
            if len(seen) == n:
                c = sum(x[2] for x in sub)
                if best == -1 or c < best: best = c
    return best

def rand_case(rnd, n, nl, nc, cmax, connected=True):
    links = []
    for _ in range(nl):
        a, b = rnd.randint(1, n), rnd.randint(1, n)
        if a != b: links.append([a, b])
    costs = []
    if connected and n > 1:
        order = list(range(1, n + 1)); rnd.shuffle(order)
        for i in range(1, n):
            costs.append([order[i], order[rnd.randint(0, i - 1)], rnd.randint(1, cmax)])
    while len(costs) < nc:
        a, b = rnd.randint(1, n), rnd.randint(1, n)
        if a != b: costs.append([a, b, rnd.randint(1, cmax)])
    rnd.shuffle(costs)
    return (n, links, costs[:max(nc, len(costs))] if connected else costs)

def stress(rnd):
    n = rnd.randint(1, 6)
    nl = rnd.randint(0, 4)
    links = []
    for _ in range(nl):
        a, b = rnd.randint(1, n), rnd.randint(1, n)
        if a != b: links.append([a, b])
    costs = []
    for _ in range(rnd.randint(0, 8)):
        a, b = rnd.randint(1, n), rnd.randint(1, n)
        if a != b: costs.append([a, b, rnd.randint(1, 20)])
    return (n, links, costs)

examples = [
    (4, [[1, 2]], [[2, 3, 5], [1, 3, 2], [3, 4, 7], [1, 4, 10]]),
    (3, [[1, 2], [2, 3], [3, 1]], [[1, 3, 100]]),
    (4, [], [[1, 2, 3], [3, 4, 4]]),
]
rnd = random.Random(302)
hidden = list(examples)
hidden += [
    (1, [], []),
    (2, [], [[1, 2, 1000000]]),
    (2, [[2, 1]], [[1, 2, 5]]),
    (2, [], []),
    (5, [[1, 2], [1, 2], [2, 1]], [[3, 4, 1], [4, 5, 1], [3, 5, 1], [2, 3, 9], [1, 5, 8]]),
    (4, [], [[1, 2, 5], [1, 2, 3], [2, 3, 5], [3, 4, 5], [4, 1, 1]]),
]
# 합이 int를 넘는 경우: 일직선 5,000개, 각 1,000,000 → 4,999,000,000
n = 5000
hidden.append((n, [], [[i, i + 1, 1000000] for i in range(1, n)]))
for (n, nl, nc, cmax, conn) in [(10, 3, 20, 50, True), (100, 30, 300, 1000, True), (1000, 200, 3000, 10**6, True),
                                (1000, 0, 1500, 10**6, False), (20000, 8000, 30000, 10**6, True),
                                (100000, 30000, 100000, 10**6, True), (20000, 19000, 300, 10**6, False),
                                (20000, 0, 30000, 3, True)]:
    hidden.append(rand_case(rnd, n, nl, nc, cmax, conn))

meta = {"title": "충전소 케이블 연결", "tags": ["유니온 파인드", "최소 신장 트리", "오버플로 주의"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "long long", "name": "solution",
                      "params": [{"name": "n", "type": "int"}, {"name": "links", "type": "vector<vector<int>>"},
                                 {"name": "costs", "type": "vector<vector<int>>"}]}}

statement = r'''
## 문제 설명

전기차 충전소 `n`곳(1번 ~ `n`번)을 통신 케이블로 연결해 모든 충전소가 서로 정보를 주고받을 수 있게 하려고 합니다. 두 충전소가 케이블로 직접 연결되어 있지 않아도, 다른 충전소를 거쳐 이어져 있으면 정보를 주고받을 수 있습니다.

- 이미 설치된 케이블 목록 `links`의 각 원소 `[a, b]`는 a번과 b번 충전소가 연결되어 있다는 뜻이며, 비용이 들지 않습니다.
- 새로 설치할 수 있는 케이블 목록 `costs`의 각 원소 `[a, b, c]`는 a번과 b번 충전소를 `c`원에 연결할 수 있다는 뜻입니다.

모든 충전소가 서로 정보를 주고받을 수 있도록 할 때 드는 **최소 비용**을 return 하도록 solution 함수를 완성해 주세요. 어떻게 해도 연결할 수 없다면 -1을 return 합니다.

## 제한사항

- 1 ≤ `n` ≤ 100,000
- 0 ≤ `links`의 길이 ≤ 100,000
  - `links`의 원소는 `[a, b]` 형태이며, 1 ≤ a, b ≤ `n`, a ≠ b 입니다.
- 0 ≤ `costs`의 길이 ≤ 100,000
  - `costs`의 원소는 `[a, b, c]` 형태이며, 1 ≤ a, b ≤ `n`, a ≠ b, 1 ≤ c ≤ 1,000,000 입니다.
- 같은 두 충전소를 잇는 케이블이 여러 개 있을 수 있습니다.

## 입출력 예

| n | links | costs | result |
|---|---|---|---|
| 4 | [[1, 2]] | [[2, 3, 5], [1, 3, 2], [3, 4, 7], [1, 4, 10]] | 9 |
| 3 | [[1, 2], [2, 3], [3, 1]] | [[1, 3, 100]] | 0 |
| 4 | [] | [[1, 2, 3], [3, 4, 4]] | -1 |

## 입출력 예 설명

**입출력 예 #1**

- 1번과 2번은 이미 연결되어 있습니다.
- 1-3번 케이블(2원)과 3-4번 케이블(7원)을 설치하면 모든 충전소가 이어지며, 9원이 가장 적은 비용입니다.

**입출력 예 #2**

- 이미 모든 충전소가 연결되어 있으므로 0원입니다.

**입출력 예 #3**

- 1, 2번 묶음과 3, 4번 묶음을 잇는 케이블이 없으므로 -1을 return 합니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

vector<int> parent;
int findRoot(int x) {
    while (parent[x] != x) { parent[x] = parent[parent[x]]; x = parent[x]; }
    return x;
}
bool unite(int a, int b) {
    a = findRoot(a); b = findRoot(b);
    if (a == b) return false;
    parent[a] = b;
    return true;
}

long long solution(int n, vector<vector<int>> links, vector<vector<int>> costs) {
    parent.assign(n + 1, 0);
    iota(parent.begin(), parent.end(), 0);
    int groups = n;
    for (auto& l : links)
        if (unite(l[0], l[1])) groups--;
    sort(costs.begin(), costs.end(), [](auto& a, auto& b) { return a[2] < b[2]; });
    long long total = 0;
    for (auto& c : costs)
        if (unite(c[0], c[1])) { total += c[2]; groups--; }
    return groups == 1 ? total : -1;
}
'''

if __name__ == "__main__":
    ex, hid = build(SET, PID, meta, statement, solution, fast, brute, examples, hidden, stress, stress_n=3000,
                    brute_limit=lambda a: len(a[2]) <= 10)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [c["output"] for c in hid])

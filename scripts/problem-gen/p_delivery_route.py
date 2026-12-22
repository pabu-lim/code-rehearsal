import itertools, random
from collections import deque
from common import build

SET, PID = "mobility-6", "delivery-route"

def bfs(maps, sr, sc):
    n, m = len(maps), len(maps[0])
    d = [[-1] * m for _ in range(n)]
    d[sr][sc] = 0; q = deque([(sr, sc)])
    while q:
        r, c = q.popleft()
        for a, b in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= a < n and 0 <= b < m and maps[a][b] != "#" and d[a][b] == -1:
                d[a][b] = d[r][c] + 1; q.append((a, b))
    return d

def points(maps):
    s, ds = None, []
    for i, r in enumerate(maps):
        for j, ch in enumerate(r):
            if ch == "S": s = (i, j)
            elif ch == "D": ds.append((i, j))
    return s, ds

def fast(maps):
    s, ds = points(maps)
    pts = [s] + ds
    dist = []
    for (r, c) in pts:
        d = bfs(maps, r, c)
        dist.append([d[a][b] for (a, b) in pts])
    if any(x == -1 for x in dist[0]): return -1
    best = None
    for perm in itertools.permutations(range(1, len(pts))):
        tot, cur = 0, 0
        for p in perm:
            tot += dist[cur][p]; cur = p
            if best is not None and tot >= best: break
        if best is None or tot < best: best = tot
    return best

def brute(maps):
    # (칸, 방문한 배달지 집합) 상태 BFS
    n, m = len(maps), len(maps[0])
    s, ds = points(maps)
    idx = {p: i for i, p in enumerate(ds)}
    full = (1 << len(ds)) - 1
    start = (s[0], s[1], 0)
    seen = {start}; q = deque([(s[0], s[1], 0, 0)])
    while q:
        r, c, mask, d = q.popleft()
        if mask == full: return d
        for a, b in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= a < n and 0 <= b < m and maps[a][b] != "#":
                nm = mask | (1 << idx[(a, b)]) if (a, b) in idx else mask
                if (a, b, nm) not in seen:
                    seen.add((a, b, nm)); q.append((a, b, nm, d + 1))
    return -1

def greedy(maps):  # 오답 확인용: 가장 가까운 배달지부터
    s, ds = points(maps)
    pts = [s] + ds
    dist = []
    for (r, c) in pts:
        d = bfs(maps, r, c); dist.append([d[a][b] for (a, b) in pts])
    if any(x == -1 for x in dist[0]): return -1
    cur, left, tot = 0, set(range(1, len(pts))), 0
    while left:
        nx = min(left, key=lambda j: (dist[cur][j], j)); tot += dist[cur][nx]; cur = nx; left.remove(nx)
    return tot

def rand_grid(rnd, n, m, pw, nd):
    g = [["#" if rnd.random() < pw else "." for _ in range(m)] for _ in range(n)]
    cells = rnd.sample([(i, j) for i in range(n) for j in range(m)], nd + 1)
    g[cells[0][0]][cells[0][1]] = "S"
    for (i, j) in cells[1:]: g[i][j] = "D"
    return ["".join(r) for r in g]

def stress(rnd):
    n, m = rnd.randint(1, 5), rnd.randint(2, 6)
    nd = rnd.randint(1, min(4, n * m - 1))
    return (rand_grid(rnd, n, m, rnd.random() * 0.4, nd),)

examples = [
    (["D..S.D.................D"],),
    (["S.#", "##.", "D.D"],),
    (["S.D", ".#.", "D.D"],),
]

meta = {"title": "배달 순서", "tags": ["BFS", "백트래킹"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "int", "name": "solution",
                      "params": [{"name": "maps", "type": "vector<string>"}]}}

statement = r'''
## 문제 설명

배달 기사가 출발지에서 출발해 배달지들을 **모두 한 번 이상** 들르려고 합니다. 지도는 문자열 배열 `maps`로 주어지며, 각 문자의 의미는 다음과 같습니다.

- `S` : 출발지 (정확히 1개)
- `D` : 배달지 (1개 이상 8개 이하)
- `.` : 도로
- `#` : 건물 (지나갈 수 없음)

기사는 한 번에 상, 하, 좌, 우로 한 칸씩 움직이며, 지도 밖으로 나갈 수 없습니다. 배달지는 어떤 순서로 들러도 되고, 배달지 칸은 그냥 지나갈 수도 있습니다. 마지막 배달지에서 배달을 마치면 끝나며, 출발지로 돌아오지 않아도 됩니다.

모든 배달지를 들르는 **최소 이동 횟수**를 return 하도록 solution 함수를 완성해 주세요. 갈 수 없는 배달지가 하나라도 있다면 -1을 return 합니다.

## 제한사항

- 1 ≤ `maps`의 길이 ≤ 50
- 1 ≤ `maps[i]`의 길이 ≤ 50, 모든 `maps[i]`의 길이는 같습니다.
- `maps[i]`는 `S`, `D`, `.`, `#`로만 이루어져 있습니다.
- `S`는 정확히 1개, `D`는 1개 이상 8개 이하입니다.

## 입출력 예

| maps | result |
|---|---|
| ["D..S.D.................D"] | 26 |
| ["S.#", "##.", "D.D"] | -1 |
| ["S.D", ".#.", "D.D"] | 6 |

## 입출력 예 설명

**입출력 예 #1**

- 출발지(3번 열)에서 가장 가까운 5번 열부터 가면 2 + 5(0번 열) + 23(23번 열) = 30번입니다.
- 0번 열부터 가면 3 + 5(5번 열) + 18(23번 열) = 26번으로 더 적습니다.
- 가장 가까운 곳부터 들르는 방법이 항상 최소는 아닙니다. 가장 적은 이동 횟수는 26번입니다.

**입출력 예 #2**

- 출발지가 건물에 막혀 배달지에 갈 수 없으므로 -1을 return 합니다.

**입출력 예 #3**

- (0, 2) → (1, 2) → (2, 2) → (2, 1) → (2, 0) 순서로 가면 2 + 2 + 2 = 6번 만에 모두 들를 수 있습니다. (행과 열은 0부터 셉니다)
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

int solution(vector<string> maps) {
    int n = maps.size(), m = maps[0].size();
    vector<pair<int, int>> pts;  // 0번: 출발지, 1번~: 배달지
    for (int i = 0; i < n; i++)
        for (int j = 0; j < m; j++)
            if (maps[i][j] == 'S') pts.insert(pts.begin(), {i, j});
            else if (maps[i][j] == 'D') pts.push_back({i, j});
    int k = pts.size();
    // 각 지점에서 BFS로 다른 지점까지의 거리
    vector<vector<int>> dist(k, vector<int>(k, -1));
    int dr[] = {1, -1, 0, 0}, dc[] = {0, 0, 1, -1};
    for (int s = 0; s < k; s++) {
        vector<vector<int>> d(n, vector<int>(m, -1));
        queue<pair<int, int>> q;
        d[pts[s].first][pts[s].second] = 0;
        q.push(pts[s]);
        while (!q.empty()) {
            auto [r, c] = q.front(); q.pop();
            for (int t = 0; t < 4; t++) {
                int a = r + dr[t], b = c + dc[t];
                if (a < 0 || b < 0 || a >= n || b >= m || maps[a][b] == '#' || d[a][b] != -1) continue;
                d[a][b] = d[r][c] + 1;
                q.push({a, b});
            }
        }
        for (int t = 0; t < k; t++) dist[s][t] = d[pts[t].first][pts[t].second];
    }
    for (int t = 1; t < k; t++)
        if (dist[0][t] == -1) return -1;
    // 배달지 방문 순서를 모두 시도 (최대 8! = 40,320가지)
    vector<int> order;
    for (int t = 1; t < k; t++) order.push_back(t);
    int best = INT_MAX;
    do {
        int total = 0, cur = 0;
        for (int p : order) { total += dist[cur][p]; cur = p; }
        best = min(best, total);
    } while (next_permutation(order.begin(), order.end()));
    return best;
}
'''

def find_greedy_trap(rnd, n, m, nd, tries=20000):
    for _ in range(tries):
        g = rand_grid(rnd, n, m, 0.25, nd)
        f = fast(g)
        if f != -1 and greedy(g) != f: return g
    return None

if __name__ == "__main__":
    rnd = random.Random(603)
    hidden = list(examples)
    hidden += [
        (["SD"],), (["S#D"],), (["DS"],), (["D", "S"],),
        (["SDDDDDDDD"],), (["DDDDSDDDD"],),
        (["D......S.D"],),
    ]
    # 가장 가까운 곳부터 가는 그리디가 틀리는 지도
    for (n, m, nd) in [(4, 6, 3), (6, 8, 4), (10, 10, 5), (15, 20, 6), (30, 30, 7)]:
        g = find_greedy_trap(rnd, n, m, nd)
        if g: hidden.append((g,))
    for (n, m, pw, nd) in [(5, 5, 0.2, 2), (20, 20, 0.3, 5), (50, 50, 0.3, 8), (50, 50, 0.1, 8), (50, 50, 0.45, 8),
                           (1, 50, 0.0, 8), (50, 1, 0.0, 8), (50, 50, 0.35, 8)]:
        hidden.append((rand_grid(rnd, n, m, pw, nd),))
    for _c in hidden:
        g = _c[0]
        assert 1 <= len(g) <= 50 and all(1 <= len(r) <= 50 and len(r) == len(g[0]) for r in g)
        assert sum(r.count("S") for r in g) == 1 and 1 <= sum(r.count("D") for r in g) <= 8
    ex, hid = build(SET, PID, meta, statement, solution, fast, brute, examples, hidden, stress, stress_n=3000,
                    brute_limit=lambda a: len(a[0]) * len(a[0][0]) * (1 << sum(r.count("D") for r in a[0])) <= 400000)
    print("examples:", [c["output"] for c in ex], "| greedy on examples:", [greedy(*c) for c in examples])
    print("hidden:", [c["output"] for c in hid])
    print("greedy 오답 케이스 수:", sum(greedy(*c["input"]) != c["output"] for c in hid))

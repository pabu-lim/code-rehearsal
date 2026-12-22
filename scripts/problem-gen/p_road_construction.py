import heapq, random
from common import build

SET, PID = "mobility-4", "road-construction"

def find(maps, ch):
    for i, r in enumerate(maps):
        if ch in r: return i, r.index(ch)

def fast(maps):
    n, m = len(maps), len(maps[0])
    sr, sc = find(maps, "S")
    INF = (10**9, 10**9)
    dist = [[INF] * m for _ in range(n)]
    dist[sr][sc] = (0, 0)
    pq = [(0, 0, sr, sc)]
    while pq:
        w, d, r, c = heapq.heappop(pq)
        if (w, d) > dist[r][c]: continue
        if maps[r][c] == "E": return [w, d]
        for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < n and 0 <= nc < m and maps[nr][nc] != "X":
                nd = (w + (maps[nr][nc] == "#"), d + 1)
                if nd < dist[nr][nc]:
                    dist[nr][nc] = nd; heapq.heappush(pq, (nd[0], nd[1], nr, nc))
    return [-1, -1]

def brute(maps):
    # 벨만-포드처럼 바뀌지 않을 때까지 완화
    n, m = len(maps), len(maps[0])
    INF = (10**9, 10**9)
    dist = {(i, j): INF for i in range(n) for j in range(m) if maps[i][j] != "X"}
    dist[find(maps, "S")] = (0, 0)
    changed = True
    while changed:
        changed = False
        for (r, c), (w, d) in list(dist.items()):
            if w == INF[0]: continue
            for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
                v = (r + dr, c + dc)
                if v in dist:
                    nd = (w + (maps[v[0]][v[1]] == "#"), d + 1)
                    if nd < dist[v]: dist[v] = nd; changed = True
    e = dist[find(maps, "E")]
    return [-1, -1] if e == INF else list(e)

def rand_grid(rnd, n, m, px, ph):
    g = [["X" if rnd.random() < px else ("#" if rnd.random() < ph else ".") for _ in range(m)] for _ in range(n)]
    cells = [(i, j) for i in range(n) for j in range(m)]
    (a, b), (c, d) = rnd.sample(cells, 2)
    g[a][b] = "S"; g[c][d] = "E"
    return ["".join(r) for r in g]

def stress(rnd):
    n, m = rnd.randint(1, 5), rnd.randint(2, 6)
    return (rand_grid(rnd, n, m, rnd.random() * 0.35, rnd.random() * 0.6),)

examples = [
    (["S.#.", "X.#.", "..#E", "...."],),
    (["S.#.", "X.#.", "..#E", "XXXX"],),
    (["SX", "XE"],),
]
rnd = random.Random(403)
hidden = list(examples)
hidden += [
    (["SE"],), (["S#E"],), (["S##E"],), (["SXE"],),
    (["S#E", "..."],),            # 돌아가면 공사 0개, 이동 4번
    (["S#.E", "#X#.", "...."],),
    (["S###", "....", "###E"],),
    (["E" + "#" * 98 + "S"],),
]
# 공사 구간을 피하려면 아주 길게 돌아가야 하는 미로
def detour(n, m):
    g = [["." for _ in range(m)] for _ in range(n)]
    for i in range(1, n - 1, 2):
        for j in range(m):
            g[i][j] = "X"
        g[i][(m - 1) if (i // 2) % 2 == 0 else 0] = "."
        g[i][m // 2] = "#"        # 지름길(공사 구간)
    g[0][0] = "S"; g[n - 1][m - 1] = "E"
    return ["".join(r) for r in g]
hidden.append((detour(99, 100),))
hidden.append((detour(51, 40),))
for (n, m, px, ph) in [(5, 5, 0.2, 0.3), (10, 10, 0.25, 0.4), (30, 30, 0.2, 0.5), (60, 70, 0.25, 0.4),
                       (100, 100, 0.2, 0.5), (100, 100, 0.3, 0.3), (100, 100, 0.05, 0.9), (100, 100, 0.4, 0.2)]:
    for _ in range(30):
        g = rand_grid(rnd, n, m, px, ph)
        if fast(g)[0] != -1 or rnd.random() < 0.2: break
    hidden.append((g,))
for _c in hidden:
    g = _c[0]
    assert 1 <= len(g) <= 100 and all(2 <= len(r) <= 100 and len(r) == len(g[0]) for r in g)
    assert sum(r.count("S") for r in g) == 1 and sum(r.count("E") for r in g) == 1

meta = {"title": "도로 공사", "tags": ["다익스트라", "격자 탐색"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "vector<int>", "name": "solution",
                      "params": [{"name": "maps", "type": "vector<string>"}]}}

statement = r'''
## 문제 설명

내비게이션이 도로 공사 구간을 최대한 피하는 경로를 안내하려고 합니다. 도시 지도는 문자열 배열 `maps`로 주어지며, 각 문자의 의미는 다음과 같습니다.

- `S` : 출발지 (정확히 1개)
- `E` : 목적지 (정확히 1개)
- `.` : 도로
- `#` : 공사 중인 도로 (지나갈 수 있음)
- `X` : 건물 (지나갈 수 없음)

차는 한 번에 상, 하, 좌, 우로 한 칸씩 움직이며, 지도 밖으로 나갈 수 없습니다. 공사 중인 칸에 들어갈 때마다 **공사 구간을 1번 지난 것**으로 셉니다.

내비게이션은 다음 순서로 경로를 고릅니다.

1. 지나는 공사 구간의 수가 **가장 적은** 경로
2. 그런 경로가 여러 개라면, 그중 **이동 횟수가 가장 적은** 경로

출발지에서 목적지까지 내비게이션이 고른 경로의 `[공사 구간 수, 이동 횟수]`를 return 하도록 solution 함수를 완성해 주세요. 목적지에 갈 수 없다면 `[-1, -1]`을 return 합니다.

## 제한사항

- 1 ≤ `maps`의 길이 ≤ 100
- 2 ≤ `maps[i]`의 길이 ≤ 100, 모든 `maps[i]`의 길이는 같습니다.
- `maps[i]`는 `S`, `E`, `.`, `#`, `X`로만 이루어져 있으며, `S`와 `E`는 지도 전체에 정확히 하나씩 있습니다.

## 입출력 예

| maps | result |
|---|---|
| ["S.#.", "X.#.", "..#E", "...."] | [0, 7] |
| ["S.#.", "X.#.", "..#E", "XXXX"] | [1, 5] |
| ["SX", "XE"] | [-1, -1] |

## 입출력 예 설명

**입출력 예 #1**

- 위쪽으로 공사 구간 (0, 2)를 지나가면 5번 만에 도착하지만 공사 구간을 1번 지납니다.
- 아래쪽 (3, 1) → (3, 2) → (3, 3)으로 돌아가면 공사 구간 없이 7번 만에 도착합니다. 공사 구간 수가 적은 쪽을 고르므로 `[0, 7]`입니다. (행과 열은 0부터 셉니다)

**입출력 예 #2**

- 아래쪽 길이 막혀 있어 공사 구간을 피할 수 없습니다. 공사 구간을 1번 지나는 경로 중 가장 짧은 것은 5번 이동합니다.

**입출력 예 #3**

- 목적지로 가는 길이 없으므로 `[-1, -1]`을 return 합니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

vector<int> solution(vector<string> maps) {
    int n = maps.size(), m = maps[0].size();
    // 비용 = (공사 구간 수, 이동 횟수)를 사전 순으로 비교하는 다익스트라
    const pair<int, int> INF = {INT_MAX, INT_MAX};
    vector<vector<pair<int, int>>> dist(n, vector<pair<int, int>>(m, INF));
    priority_queue<tuple<int, int, int, int>, vector<tuple<int, int, int, int>>, greater<>> pq;
    for (int i = 0; i < n; i++)
        for (int j = 0; j < m; j++)
            if (maps[i][j] == 'S') { dist[i][j] = {0, 0}; pq.push({0, 0, i, j}); }
    int dr[] = {1, -1, 0, 0}, dc[] = {0, 0, 1, -1};
    while (!pq.empty()) {
        auto [w, d, r, c] = pq.top(); pq.pop();
        if (make_pair(w, d) > dist[r][c]) continue;
        if (maps[r][c] == 'E') return {w, d};
        for (int k = 0; k < 4; k++) {
            int nr = r + dr[k], nc = c + dc[k];
            if (nr < 0 || nc < 0 || nr >= n || nc >= m || maps[nr][nc] == 'X') continue;
            pair<int, int> nd = {w + (maps[nr][nc] == '#'), d + 1};
            if (nd < dist[nr][nc]) {
                dist[nr][nc] = nd;
                pq.push({nd.first, nd.second, nr, nc});
            }
        }
    }
    return {-1, -1};
}
'''

if __name__ == "__main__":
    ex, hid = build(SET, PID, meta, statement, solution, fast, brute, examples, hidden, stress, stress_n=4000,
                    brute_limit=lambda a: len(a[0]) * len(a[0][0]) <= 2500)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [c["output"] for c in hid])

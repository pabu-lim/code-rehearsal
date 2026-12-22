from collections import deque
import random
from common import build

SET, PID = "mobility-1", "ev-charging-route"

def find(maps, ch):
    for i, row in enumerate(maps):
        j = row.find(ch)
        if j >= 0: return i, j

def fast(maps, battery):
    n, m = len(maps), len(maps[0])
    sr, sc = find(maps, "S")
    seen = set([(sr, sc, battery)])
    q = deque([(sr, sc, battery, 0)])
    while q:
        r, c, b, d = q.popleft()
        if maps[r][c] == "E": return d
        if b == 0: continue
        for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
            nr, nc = r+dr, c+dc
            if 0 <= nr < n and 0 <= nc < m and maps[nr][nc] != "#":
                nb = battery if maps[nr][nc] == "C" else b - 1
                if (nr, nc, nb) not in seen:
                    seen.add((nr, nc, nb)); q.append((nr, nc, nb, d+1))
    return -1

def brute(maps, battery):
    # 걸음 수별로 "각 칸에 도착했을 때 남을 수 있는 최대 배터리"를 갱신하는 DP
    n, m = len(maps), len(maps[0])
    sr, sc = find(maps, "S")
    best = {(sr, sc): battery}
    limit = n * m * (battery + 1) + 5
    for step in range(limit + 1):
        if any(maps[r][c] == "E" for (r, c) in best): return step
        nxt = {}
        for (r, c), b in best.items():
            if b == 0: continue
            for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
                nr, nc = r+dr, c+dc
                if 0 <= nr < n and 0 <= nc < m and maps[nr][nc] != "#":
                    nb = battery if maps[nr][nc] == "C" else b - 1
                    if nxt.get((nr, nc), -1) < nb: nxt[(nr, nc)] = nb
        if not nxt: return -1
        best = nxt
    return -1

def rand_grid(rnd, n, m, pw, pc):
    g = [["#" if rnd.random() < pw else ("C" if rnd.random() < pc else ".") for _ in range(m)] for _ in range(n)]
    cells = [(i, j) for i in range(n) for j in range(m)]
    (a, b), (c, d) = rnd.sample(cells, 2)
    g[a][b] = "S"; g[c][d] = "E"
    return ["".join(r) for r in g]

def stress(rnd):
    n, m = rnd.randint(1, 5), rnd.randint(2, 5)
    return (rand_grid(rnd, n, m, rnd.random() * 0.4, rnd.random() * 0.3), rnd.randint(1, 6))

ex1 = ["S....",
       "..#..",
       "#...E",
       "C.##."]
examples = [
    (["S..C..E"], 3),
    (["S..C..E"], 2),
    (ex1, 5),
]
rnd = random.Random(7)
hidden = list(examples)
hidden += [
    (["SE"], 1),
    (["S#E"], 50),
    (["S.......E"], 8),
    (["S.......E"], 7),
    (["SC", "CE"], 1),
    (["S.C.C.C.C.C.E"], 2),
    (["S.C.C.C..C.E"], 2),
    (["S..", "##.", "C..", ".##", "..E"], 6),
    (["S..", "##.", "C..", ".##", "..E"], 5),
]
# 길에서 벗어나 충전하고 돌아와야 하는 경우
hidden.append((["....C.....", "S........E"], 6))
hidden.append((["....C.....", "S........E"], 5))
hidden.append((["....C.....", "S........E"], 9))
# 지그재그 긴 미로 + 충전소
def snake(n, m, every):
    # 지그재그 한 줄 길. 길을 따라 every칸마다 충전소
    g = [["#"] * m for _ in range(n)]
    path = []
    for i in range(0, n, 2):
        cols = range(m) if (i // 2) % 2 == 0 else range(m - 1, -1, -1)
        path += [(i, j) for j in cols]
        if i + 1 < n:
            last = path[-1]
            path.append((i + 1, last[1]))
    for k, (i, j) in enumerate(path):
        g[i][j] = "C" if k % every == 0 and k > 0 else "."
    g[path[0][0]][path[0][1]] = "S"
    g[path[-1][0]][path[-1][1]] = "E"
    return ["".join(r) for r in g]
hidden.append((snake(49, 50, 40), 40))
hidden.append((snake(49, 50, 40), 39))
for (n, m, pw, pc, b) in [(10, 10, 0.25, 0.08, 5), (20, 20, 0.3, 0.05, 8), (30, 40, 0.25, 0.03, 12),
                          (50, 50, 0.2, 0.02, 15), (50, 50, 0.3, 0.05, 6), (50, 50, 0.1, 0.0, 100),
                          (50, 50, 0.25, 0.01, 20), (50, 50, 0.35, 0.04, 10)]:
    for _ in range(50):
        g = rand_grid(rnd, n, m, pw, pc)
        if fast(g, b) != -1 or rnd.random() < 0.15: break
    hidden.append((g, b))

# 흔한 오답(그리디/칸 방문 체크)을 걸러 내는 케이스 (extra_search.py로 찾음)
import json as _json
for _c in _json.load(open(__import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), "extra.json")))["ev"]:
    hidden.append(tuple(_c))

meta = {"title": "전기차 충전 경로", "tags": ["BFS", "상태 공간 탐색"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "int", "name": "solution",
                      "params": [{"name": "maps", "type": "vector<string>"}, {"name": "battery", "type": "int"}]}}

statement = r'''
## 문제 설명

전기차가 격자 모양의 도시에서 출발지부터 목적지까지 이동하려고 합니다. 도시 지도는 문자열 배열 `maps`로 주어지며, 각 문자의 의미는 다음과 같습니다.

- `S` : 출발지 (정확히 1개)
- `E` : 목적지 (정확히 1개)
- `.` : 지나갈 수 있는 도로
- `C` : 충전소 (지나갈 수 있는 도로)
- `#` : 건물 (지나갈 수 없음)

전기차는 한 번에 상, 하, 좌, 우로 한 칸씩 움직이며, 지도 밖으로 나갈 수 없습니다. 배터리 규칙은 다음과 같습니다.

- 배터리는 최대 `battery`만큼 충전되며, 출발할 때는 가득 차 있습니다.
- 한 칸 움직일 때마다 배터리가 1 줄어듭니다. 배터리가 0이면 더 움직일 수 없습니다.
- 충전소 칸에 도착하면 그 즉시 배터리가 가득 찹니다. 충전에는 이동 횟수가 들지 않으며, 같은 충전소를 여러 번 이용할 수 있습니다.
- 배터리가 0이 되는 순간 목적지나 충전소에 도착했다면 문제없습니다.

출발지에서 목적지까지 가는 **최소 이동 횟수**를 return 하도록 solution 함수를 완성해 주세요. 목적지에 갈 수 없다면 -1을 return 합니다.

## 제한사항

- 1 ≤ `maps`의 길이 ≤ 50
- 2 ≤ `maps[i]`의 길이 ≤ 50, 모든 `maps[i]`의 길이는 같습니다.
- `maps[i]`는 `S`, `E`, `.`, `C`, `#`로만 이루어져 있으며, `S`와 `E`는 지도 전체에 정확히 하나씩 있습니다.
- 1 ≤ `battery` ≤ 100

## 입출력 예

| maps | battery | result |
|---|---|---|
| ["S..C..E"] | 3 | 6 |
| ["S..C..E"] | 2 | -1 |
| ["S....", "..#..", "#...E", "C.##."] | 5 | 10 |

## 입출력 예 설명

**입출력 예 #1**

- 오른쪽으로 3칸 가면 배터리가 0이 되는 순간 충전소에 도착해 다시 가득 찹니다. 다시 3칸 가면 목적지입니다. 6번 이동합니다.

**입출력 예 #2**

- 배터리 2로는 충전소까지 갈 수 없으므로 -1을 return 합니다.

**입출력 예 #3**

- 목적지까지 가장 짧은 길은 6번 이동이지만, 배터리 5로는 중간에 멈춥니다.
- 아래쪽 (3, 0)의 충전소까지 5번 이동하면 배터리가 0이 되는 순간 충전소에 도착해 가득 찹니다. 그곳에서 (3, 1) → (2, 1) → (2, 2) → (2, 3) → (2, 4)로 5번 더 이동하면 목적지입니다. 모두 10번 이동합니다. (행과 열은 0부터 셉니다)
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

int solution(vector<string> maps, int battery) {
    int n = maps.size(), m = maps[0].size();
    // dist[r][c][b]: (r, c)에 배터리 b로 도착하는 최소 이동 횟수
    vector<int> dist(n * m * (battery + 1), -1);
    auto id = [&](int r, int c, int b) { return (r * m + c) * (battery + 1) + b; };
    queue<tuple<int, int, int>> q;
    for (int i = 0; i < n; i++)
        for (int j = 0; j < m; j++)
            if (maps[i][j] == 'S') { dist[id(i, j, battery)] = 0; q.push({i, j, battery}); }
    int dr[] = {1, -1, 0, 0}, dc[] = {0, 0, 1, -1};
    while (!q.empty()) {
        auto [r, c, b] = q.front(); q.pop();
        int d = dist[id(r, c, b)];
        if (maps[r][c] == 'E') return d;
        if (b == 0) continue;
        for (int k = 0; k < 4; k++) {
            int nr = r + dr[k], nc = c + dc[k];
            if (nr < 0 || nc < 0 || nr >= n || nc >= m || maps[nr][nc] == '#') continue;
            int nb = maps[nr][nc] == 'C' ? battery : b - 1;
            if (dist[id(nr, nc, nb)] != -1) continue;
            dist[id(nr, nc, nb)] = d + 1;
            q.push({nr, nc, nb});
        }
    }
    return -1;
}
'''

if __name__ == "__main__":
    ex, hid = build(SET, PID, meta, statement, solution, fast, brute, examples, hidden, stress, stress_n=3000,
                    brute_limit=lambda a: len(a[0]) * len(a[0][0]) * (a[1] + 1) <= 300000)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [c["output"] for c in hid])

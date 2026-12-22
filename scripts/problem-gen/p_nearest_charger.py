import random
from collections import deque
from common import build

SET, PID = "mobility-6", "nearest-charger"

def fast(maps):
    n, m = len(maps), len(maps[0])
    dist = [[-1] * m for _ in range(n)]
    q = deque()
    for i in range(n):
        for j in range(m):
            if maps[i][j] == "C": dist[i][j] = 0; q.append((i, j))
    while q:
        r, c = q.popleft()
        for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
            a, b = r + dr, c + dc
            if 0 <= a < n and 0 <= b < m and maps[a][b] != "#" and dist[a][b] == -1:
                dist[a][b] = dist[r][c] + 1; q.append((a, b))
    far, lost = 0, 0
    for i in range(n):
        for j in range(m):
            if maps[i][j] == ".":
                if dist[i][j] == -1: lost += 1
                else: far = max(far, dist[i][j])
    return [far, lost]

def brute(maps):
    # 도로 칸마다 따로 BFS
    n, m = len(maps), len(maps[0])
    far, lost = 0, 0
    for i in range(n):
        for j in range(m):
            if maps[i][j] != ".": continue
            seen = {(i, j)}; q = deque([(i, j, 0)]); found = -1
            while q:
                r, c, d = q.popleft()
                if maps[r][c] == "C": found = d; break
                for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
                    a, b = r + dr, c + dc
                    if 0 <= a < n and 0 <= b < m and maps[a][b] != "#" and (a, b) not in seen:
                        seen.add((a, b)); q.append((a, b, d + 1))
            if found == -1: lost += 1
            else: far = max(far, found)
    return [far, lost]

def rand_grid(rnd, n, m, pw, nc):
    g = [["#" if rnd.random() < pw else "." for _ in range(m)] for _ in range(n)]
    for _ in range(nc):
        g[rnd.randrange(n)][rnd.randrange(m)] = "C"
    if not any("C" in r for r in g): g[0][0] = "C"
    return ["".join(r) for r in g]

def stress(rnd):
    n, m = rnd.randint(1, 6), rnd.randint(1, 6)
    return (rand_grid(rnd, n, m, rnd.random() * 0.6, rnd.randint(1, 3)),)

examples = [
    (["C..#", "..##", "#..C", "#.#."],),
    (["C#.", "##."],),
    (["C"],),
]
rnd = random.Random(602)
hidden = list(examples)
hidden += [
    (["C."],), (["C#"],), (["CC"],), (["." * 299 + "C"],), (["C" + "." * 299],),
    (["C" + "." * 149 + "#" + "." * 149],),
    (["C" + "." * 298 + "C"],),
]
big = [["."] * 300 for _ in range(300)]
big[0][0] = "C"
hidden.append((["".join(r) for r in big],))                     # 가장 먼 칸 거리 598
big[299][299] = "C"
hidden.append((["".join(r) for r in big],))
# 지그재그 미로 끝에 충전소 1개
g = []
for i in range(299):
    if i % 2 == 0: g.append(list("." * 300))
    elif i % 4 == 1: g.append(list("#" * 299 + "."))
    else: g.append(list("." + "#" * 299))
g[298][299 if (298 // 2) % 2 == 0 else 0] = "C"
hidden.append((["".join(r) for r in g],))
for (n, m, pw, nc) in [(5, 5, 0.3, 1), (10, 10, 0.3, 2), (30, 40, 0.35, 3), (100, 100, 0.3, 5), (300, 300, 0.3, 1),
                       (300, 300, 0.4, 30), (300, 300, 0.2, 300), (300, 300, 0.5, 10), (250, 300, 0.1, 2)]:
    hidden.append((rand_grid(rnd, n, m, pw, nc),))
for _c in hidden:
    g = _c[0]
    assert 1 <= len(g) <= 300 and all(1 <= len(r) <= 300 and len(r) == len(g[0]) for r in g) and any("C" in r for r in g)

meta = {"title": "가장 가까운 충전소", "tags": ["BFS", "다중 시작점 BFS"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "vector<int>", "name": "solution",
                      "params": [{"name": "maps", "type": "vector<string>"}]}}

statement = r'''
## 문제 설명

전기차 충전소를 새로 지을 위치를 정하기 위해, 도시의 각 도로에서 가장 가까운 충전소까지 얼마나 걸리는지 조사하려고 합니다.

도시 지도는 문자열 배열 `maps`로 주어지며, 각 문자의 의미는 다음과 같습니다.

- `C` : 충전소 (지나갈 수 있음, 1개 이상)
- `.` : 도로
- `#` : 건물 (지나갈 수 없음)

차는 한 번에 상, 하, 좌, 우로 한 칸씩 움직이며, 지도 밖으로 나갈 수 없습니다. 어떤 도로 칸에서 **가장 가까운 충전소까지의 거리**는 그 칸에서 아무 충전소에나 도착하는 최소 이동 횟수입니다.

다음 두 값을 `[가장 먼 거리, 충전소에 갈 수 없는 도로 칸 수]` 형태로 return 하도록 solution 함수를 완성해 주세요.

- **가장 먼 거리**: 충전소에 갈 수 있는 도로(`.`) 칸들의 "가장 가까운 충전소까지의 거리" 중 최댓값. 그런 칸이 없으면 0입니다.
- **충전소에 갈 수 없는 도로 칸 수**: 어떤 충전소에도 갈 수 없는 도로(`.`) 칸의 개수.

## 제한사항

- 1 ≤ `maps`의 길이 ≤ 300
- 1 ≤ `maps[i]`의 길이 ≤ 300, 모든 `maps[i]`의 길이는 같습니다.
- `maps[i]`는 `C`, `.`, `#`로만 이루어져 있으며, `C`는 1개 이상 있습니다.

## 입출력 예

| maps | result |
|---|---|
| ["C..#", "..##", "#..C", "#.#."] | [3, 0] |
| ["C#.", "##."] | [0, 2] |
| ["C"] | [0, 0] |

## 입출력 예 설명

**입출력 예 #1**

- 도로 칸마다 가장 가까운 충전소까지의 거리를 적으면 다음과 같습니다. (`C`는 0)

```
0 1 2 #
1 2 # #
# 2 1 0
# 3 # 1
```

- 가장 먼 도로 칸은 (3, 1)로, (2, 1) → (2, 2) → (2, 3)의 충전소까지 3번 이동합니다. (행과 열은 0부터 셉니다)
- 모든 도로 칸이 충전소에 갈 수 있으므로 `[3, 0]`입니다.

**입출력 예 #2**

- 오른쪽 도로 칸 2개는 건물에 막혀 충전소에 갈 수 없습니다. 충전소에 갈 수 있는 도로 칸이 없으므로 가장 먼 거리는 0입니다.

**입출력 예 #3**

- 도로 칸이 없으므로 `[0, 0]`입니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

vector<int> solution(vector<string> maps) {
    int n = maps.size(), m = maps[0].size();
    // 모든 충전소에서 동시에 BFS를 시작한다 (칸마다 따로 BFS를 돌리면 느리다)
    vector<vector<int>> dist(n, vector<int>(m, -1));
    queue<pair<int, int>> q;
    for (int i = 0; i < n; i++)
        for (int j = 0; j < m; j++)
            if (maps[i][j] == 'C') { dist[i][j] = 0; q.push({i, j}); }
    int dr[] = {1, -1, 0, 0}, dc[] = {0, 0, 1, -1};
    while (!q.empty()) {
        auto [r, c] = q.front(); q.pop();
        for (int d = 0; d < 4; d++) {
            int a = r + dr[d], b = c + dc[d];
            if (a < 0 || b < 0 || a >= n || b >= m || maps[a][b] == '#' || dist[a][b] != -1) continue;
            dist[a][b] = dist[r][c] + 1;
            q.push({a, b});
        }
    }
    int far = 0, lost = 0;
    for (int i = 0; i < n; i++)
        for (int j = 0; j < m; j++)
            if (maps[i][j] == '.') {
                if (dist[i][j] == -1) lost++;
                else far = max(far, dist[i][j]);
            }
    return {far, lost};
}
'''

if __name__ == "__main__":
    ex, hid = build(SET, PID, meta, statement, solution, fast, brute, examples, hidden, stress, stress_n=4000,
                    brute_limit=lambda a: len(a[0]) * len(a[0][0]) <= 400)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [c["output"] for c in hid[3:]])

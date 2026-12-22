import random
from collections import deque
from common import build

SET, PID = "mobility-7", "parking-tower"

def find(floors, ch):
    for f, g in enumerate(floors):
        for r, row in enumerate(g):
            c = row.find(ch)
            if c >= 0: return (f, r, c)

def fast(floors):
    F, n, m = len(floors), len(floors[0]), len(floors[0][0])
    s = find(floors, "S")
    dist = {s: 0}; q = deque([s])
    while q:
        f, r, c = q.popleft()
        if floors[f][r][c] == "T": return dist[(f, r, c)]
        nxt = [(f, r + 1, c), (f, r - 1, c), (f, r, c + 1), (f, r, c - 1)]
        if floors[f][r][c] == "E":
            nxt += [(f + 1, r, c), (f - 1, r, c)]
        for (a, b, d) in nxt:
            if not (0 <= a < F and 0 <= b < n and 0 <= d < m): continue
            ch = floors[a][b][d]
            if ch == "#": continue
            if a != f and ch != "E": continue          # 층 이동은 엘리베이터 칸끼리만
            if (a, b, d) not in dist:
                dist[(a, b, d)] = dist[(f, r, c)] + 1; q.append((a, b, d))
    return -1

def brute(floors):
    # 칸을 번호로 바꾼 그래프에서 '바뀌지 않을 때까지' 거리 완화
    F, n, m = len(floors), len(floors[0]), len(floors[0][0])
    cells = [(f, r, c) for f in range(F) for r in range(n) for c in range(m) if floors[f][r][c] != "#"]
    INF = 10**9
    d = {x: INF for x in cells}
    d[find(floors, "S")] = 0
    edges = []
    for (f, r, c) in cells:
        for (a, b, e) in ((f, r + 1, c), (f, r - 1, c), (f, r, c + 1), (f, r, c - 1)):
            if (a, b, e) in d: edges.append(((f, r, c), (a, b, e)))
        if floors[f][r][c] == "E":
            for a in (f - 1, f + 1):
                if 0 <= a < F and floors[a][r][c] == "E": edges.append(((f, r, c), (a, r, c)))
    changed = True
    while changed:
        changed = False
        for u, v in edges:
            if d[u] + 1 < d[v]: d[v] = d[u] + 1; changed = True
    t = d[find(floors, "T")]
    return -1 if t == INF else t

def rand_tower(rnd, F, n, m, pw, pe):
    fl = [[["#" if rnd.random() < pw else ("E" if rnd.random() < pe else ".") for _ in range(m)] for _ in range(n)] for _ in range(F)]
    # 엘리베이터 기둥: 같은 위치가 여러 층에 걸쳐 E가 되도록 몇 개 세움
    for _ in range(rnd.randint(1, 3)):
        r, c = rnd.randrange(n), rnd.randrange(m)
        lo = rnd.randrange(F); hi = rnd.randrange(lo, F)
        for f in range(lo, hi + 1): fl[f][r][c] = "E"
    cells = [(f, r, c) for f in range(F) for r in range(n) for c in range(m)]
    (a, b, c), (d, e, g) = rnd.sample(cells, 2)
    fl[a][b][c] = "S"; fl[d][e][g] = "T"
    return [["".join(row) for row in fl[f]] for f in range(F)]

def stress(rnd):
    F, n, m = rnd.randint(1, 3), rnd.randint(1, 3), rnd.randint(1, 3)
    if F * n * m < 2: m = 2
    return (rand_tower(rnd, F, n, m, rnd.random() * 0.4, rnd.random() * 0.5),)

examples = [
    ([["S.E", "##.", "..."], ["..E", ".#.", "T.."]],),
    ([["S.E"], ["E.T"]],),
    ([["SE"], ["#E"], ["TE"]],),
]
rnd = random.Random(702)
hidden = list(examples)
hidden += [
    ([["ST"]],), ([["S#T"]],), ([["S"], ["T"]],), ([["SE"], ["TE"]],),
    ([["SE"], [".."], ["TE"]],),                           # 2층에 엘리베이터가 없어 3층으로 못 감
    ([["SE"], [".E"], ["TE"]],),
    ([["S.E"], ["E.E"], ["T.."]],),
    ([["S" + "." * 48 + "E"]] + [["#" * 49 + "E"] for _ in range(8)] + [["T" + "." * 48 + "E"]],),
]
for (F, n, m, pw, pe) in [(2, 5, 5, 0.25, 0.1), (3, 10, 10, 0.3, 0.05), (5, 20, 20, 0.3, 0.02), (10, 50, 50, 0.3, 0.01),
                          (10, 50, 50, 0.2, 0.002), (10, 50, 50, 0.4, 0.05), (7, 30, 50, 0.25, 0.01), (10, 50, 50, 0.1, 0.0)]:
    for _ in range(40):
        t = rand_tower(rnd, F, n, m, pw, pe)
        if fast(t) != -1 or rnd.random() < 0.15: break
    hidden.append((t,))
for _c in hidden:
    t = _c[0]
    assert 1 <= len(t) <= 10 and all(len(g) == len(t[0]) and 1 <= len(g) <= 50 for g in t)
    assert all(len(r) == len(t[0][0]) and 1 <= len(r) <= 50 for g in t for r in g)
    assert sum(r.count("S") for g in t for r in g) == 1 and sum(r.count("T") for g in t for r in g) == 1

meta = {"title": "주차 타워", "tags": ["BFS", "격자 탐색"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "int", "name": "solution",
                      "params": [{"name": "floors", "type": "vector<vector<string>>"}]}}

statement = r'''
## 문제 설명

여러 층으로 된 주차 타워에서 입구에 들어온 차를 비어 있는 주차 칸까지 안내하려고 합니다. 주차 타워의 지도는 `floors`로 주어지며, `floors[f]`는 `f`층의 지도(문자열 배열)입니다. (`floors[0]`이 가장 아래층입니다)

각 문자의 의미는 다음과 같습니다.

- `S` : 차가 처음 있는 칸 (타워 전체에 정확히 1개)
- `T` : 주차할 칸 (타워 전체에 정확히 1개)
- `.` : 통로
- `E` : 엘리베이터 칸 (통로처럼 지나갈 수도 있음)
- `#` : 기둥이나 벽 (지나갈 수 없음)

차는 다음과 같이 움직이며, 한 번 움직일 때마다 이동 횟수가 1 늘어납니다.

- 같은 층에서 상, 하, 좌, 우로 한 칸 이동합니다. 지도 밖으로는 나갈 수 없습니다.
- 엘리베이터 칸에 있을 때는 **바로 위층이나 바로 아래층의 같은 위치**로 이동할 수 있습니다. 단, 그 위치도 **엘리베이터 칸**이어야 합니다. 한 번에 한 층씩만 움직입니다.

차가 주차할 칸까지 가는 **최소 이동 횟수**를 return 하도록 solution 함수를 완성해 주세요. 갈 수 없다면 -1을 return 합니다.

## 제한사항

- 1 ≤ `floors`의 길이(층 수) ≤ 10
- 1 ≤ 각 층의 행 수 ≤ 50, 1 ≤ 각 층의 열 수 ≤ 50이며, 모든 층의 크기는 같습니다.
- 지도는 `S`, `T`, `.`, `E`, `#`로만 이루어져 있습니다.

## 입출력 예

| floors | result |
|---|---|
| [["S.E", "##.", "..."], ["..E", ".#.", "T.."]] | 7 |
| [["S.E"], ["E.T"]] | -1 |
| [["SE"], ["#E"], ["TE"]] | 4 |

## 입출력 예 설명

**입출력 예 #1**

- 0층에서 (0, 1), (0, 2)의 엘리베이터로 2번 이동한 뒤, 1층의 (0, 2) 엘리베이터로 올라갑니다(3번).
- 1층에서 (1, 2) → (2, 2) → (2, 1) → (2, 0)으로 4번 더 가면 주차 칸입니다. 모두 7번입니다. (행과 열은 0부터 셉니다)

**입출력 예 #2**

- 0층 (0, 2)의 엘리베이터 바로 위인 1층 (0, 2)는 엘리베이터 칸이 아니라 올라갈 수 없습니다.

**입출력 예 #3**

- 0층에서 엘리베이터로 1번 이동하고, 1층과 2층으로 한 층씩 올라간 뒤(2번), 왼쪽 주차 칸으로 1번 이동합니다. 모두 4번입니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

int solution(vector<vector<string>> floors) {
    int F = floors.size(), n = floors[0].size(), m = floors[0][0].size();
    // dist[f][r][c]: 처음 칸에서의 최소 이동 횟수
    vector<vector<vector<int>>> dist(F, vector<vector<int>>(n, vector<int>(m, -1)));
    queue<tuple<int, int, int>> q;
    for (int f = 0; f < F; f++)
        for (int r = 0; r < n; r++)
            for (int c = 0; c < m; c++)
                if (floors[f][r][c] == 'S') { dist[f][r][c] = 0; q.push({f, r, c}); }
    int dr[] = {1, -1, 0, 0}, dc[] = {0, 0, 1, -1};
    while (!q.empty()) {
        auto [f, r, c] = q.front(); q.pop();
        int d = dist[f][r][c];
        if (floors[f][r][c] == 'T') return d;
        vector<tuple<int, int, int>> nexts;
        for (int k = 0; k < 4; k++) nexts.push_back({f, r + dr[k], c + dc[k]});
        if (floors[f][r][c] == 'E') { nexts.push_back({f + 1, r, c}); nexts.push_back({f - 1, r, c}); }
        for (auto [a, b, e] : nexts) {
            if (a < 0 || b < 0 || e < 0 || a >= F || b >= n || e >= m) continue;
            char ch = floors[a][b][e];
            if (ch == '#' || dist[a][b][e] != -1) continue;
            if (a != f && ch != 'E') continue;  // 층 이동은 엘리베이터 칸끼리만
            dist[a][b][e] = d + 1;
            q.push({a, b, e});
        }
    }
    return -1;
}
'''

if __name__ == "__main__":
    ex, hid = build(SET, PID, meta, statement, solution, fast, brute, examples, hidden, stress, stress_n=4000,
                    brute_limit=lambda a: len(a[0]) * len(a[0][0]) * len(a[0][0][0]) <= 800)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [c["output"] for c in hid])

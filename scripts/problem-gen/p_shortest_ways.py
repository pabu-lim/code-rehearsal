import random
from collections import deque
from common import build_labeled

SET, PID = "mobility-10", "shortest-ways"
MOD = 1_000_000_007

def find(maps, ch):
    for i, r in enumerate(maps):
        if ch in r: return i, r.index(ch)

def fast(maps):
    n, m = len(maps), len(maps[0])
    s, e = find(maps, "S"), find(maps, "E")
    dist = [[-1] * m for _ in range(n)]; cnt = [[0] * m for _ in range(n)]
    dist[s[0]][s[1]] = 0; cnt[s[0]][s[1]] = 1
    q = deque([s])
    while q:
        r, c = q.popleft()
        for a, b in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= a < n and 0 <= b < m and maps[a][b] != "#":
                if dist[a][b] == -1:
                    dist[a][b] = dist[r][c] + 1; cnt[a][b] = cnt[r][c]; q.append((a, b))
                elif dist[a][b] == dist[r][c] + 1:
                    cnt[a][b] = (cnt[a][b] + cnt[r][c]) % MOD
    d = dist[e[0]][e[1]]
    return [] if d == -1 else [d, cnt[e[0]][e[1]]]

def brute(maps):
    # 최단 거리를 구한 뒤, 그 길이의 경로를 DFS로 하나하나 센다
    n, m = len(maps), len(maps[0])
    s, e = find(maps, "S"), find(maps, "E")
    seen = {s}; q = deque([(s, 0)]); D = -1
    while q:
        (r, c), d = q.popleft()
        if (r, c) == e: D = d; break
        for a, b in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= a < n and 0 <= b < m and maps[a][b] != "#" and (a, b) not in seen:
                seen.add((a, b)); q.append(((a, b), d + 1))
    if D == -1: return []
    count = 0
    def dfs(r, c, depth, path):
        nonlocal count
        if depth == D:
            if (r, c) == e: count += 1
            return
        for a, b in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= a < n and 0 <= b < m and maps[a][b] != "#" and (a, b) not in path:
                path.add((a, b)); dfs(a, b, depth + 1, path); path.remove((a, b))
    dfs(s[0], s[1], 0, {s})
    return [D, count % MOD]

def rand_grid(rnd, n, m, pw):
    g = [["#" if rnd.random() < pw else "." for _ in range(m)] for _ in range(n)]
    (a, b), (c, d) = rnd.sample([(i, j) for i in range(n) for j in range(m)], 2)
    g[a][b] = "S"; g[c][d] = "E"
    return ["".join(r) for r in g]

def stress(rnd):
    n, m = rnd.randint(1, 4), rnd.randint(2, 5)
    return (rand_grid(rnd, n, m, rnd.random() * 0.4),)

def validate(maps):
    assert 1 <= len(maps) <= 300 and all(1 <= len(r) <= 300 and len(r) == len(maps[0]) for r in maps)
    assert sum(r.count("S") for r in maps) == 1 and sum(r.count("E") for r in maps) == 1
    assert all(ch in "SE.#" for r in maps for ch in r)

examples = [
    (["S..", "...", "..E"],),
    (["S.#", ".#.", "#.E"],),
    (["S.#", "..#", "#.E"],),
]
rnd = random.Random(1002)
H = [("예시", examples[0]), ("예시/빈 결과", examples[1]), ("예시", examples[2])]
H += [
    ("최소", (["SE"],)),
    ("최소", (["S", "E"],)),
    ("최소/빈 결과", (["S#E"],)),
    ("경계-같음", (["S..", ".#.", "..E"],)),           # 길이 4인 경로 2개 (위·아래로 돌기)
    ("경계-초과", (["S..", "##.", "..E"],)),           # 한쪽이 막혀 경로 1개
    ("경계-초과", (["S...", ".##.", "...E"],)),        # 같은 길이 2개
    ("경계-초과", (["S....", ".###.", ".#...", "...#E"],)),   # 한쪽이 1칸 더 길면 세지 않음
    ("빈 결과", (["S.#..", "..#.E"],)),
]
def open_grid(n, m):
    g = [["."] * m for _ in range(n)]
    g[0][0] = "S"; g[n - 1][m - 1] = "E"
    return ["".join(r) for r in g]
H.append(("int 초과", (open_grid(17, 18),)))           # C(33, 16) = 1,166,803,110 > int 최댓값 → 나머지로
H.append(("int 초과", (open_grid(40, 40),)))
H.append(("최대/int 초과", (open_grid(300, 300),)))
# 체스판 모양 기둥: 경로 수가 많고 다양
g = [["#" if (i % 2 == 1 and j % 2 == 1) else "." for j in range(300)] for i in range(300)]
g[0][0] = "S"; g[299][299] = "E"
H.append(("최대/int 초과", (["".join(r) for r in g],)))
for (n, m, pw) in [(5, 5, 0.2), (10, 10, 0.25), (30, 30, 0.3), (100, 100, 0.2), (300, 300, 0.3), (300, 300, 0.45), (200, 300, 0.1)]:
    for _ in range(30):
        gg = rand_grid(rnd, n, m, pw)
        if fast(gg) or rnd.random() < 0.15: break
    H.append(("무작위", (gg,)))

meta = {"title": "가장 빠른 길의 수", "tags": ["BFS", "격자 탐색", "경우의 수", "오버플로 주의"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "vector<int>", "name": "solution",
                      "params": [{"name": "maps", "type": "vector<string>"}]}}

statement = r'''
## 문제 설명

내비게이션이 출발지에서 목적지까지 가장 빨리 가는 길이 몇 가지인지 알려 주려고 합니다. 지도는 문자열 배열 `maps`로 주어지며, 각 문자의 의미는 다음과 같습니다.

- `S` : 출발지 (정확히 1개)
- `E` : 목적지 (정확히 1개)
- `.` : 도로
- `#` : 건물 (지나갈 수 없음)

차는 한 번에 상, 하, 좌, 우로 한 칸씩 움직이며, 지도 밖으로 나갈 수 없습니다. **가장 빠른 길**은 이동 횟수가 가장 적은 길입니다. 지나가는 칸의 순서가 하나라도 다르면 다른 길입니다.

`[가장 빠른 길의 이동 횟수, 가장 빠른 길의 수를 1,000,000,007로 나눈 나머지]`를 return 하도록 solution 함수를 완성해 주세요. 목적지에 갈 수 없다면 빈 배열을 return 합니다.

## 제한사항

- 1 ≤ `maps`의 길이 ≤ 300
- 1 ≤ `maps[i]`의 길이 ≤ 300, 모든 `maps[i]`의 길이는 같습니다.
- `maps[i]`는 `S`, `E`, `.`, `#`로만 이루어져 있으며, `S`와 `E`는 지도 전체에 정확히 하나씩 있습니다.

## 입출력 예

| maps | result |
|---|---|
| ["S..", "...", "..E"] | [4, 6] |
| ["S.#", ".#.", "#.E"] | [] |
| ["S.#", "..#", "#.E"] | [4, 2] |

## 입출력 예 설명

**입출력 예 #1**

- 오른쪽으로 2번, 아래로 2번 가는 순서를 바꾸는 방법은 6가지이며, 모두 4번 이동하는 가장 빠른 길입니다.

**입출력 예 #2**

- 출발지에서 갈 수 있는 칸이 건물에 막혀 목적지에 갈 수 없습니다.

**입출력 예 #3**

- (0, 0) → (0, 1) → (1, 1) → (2, 1) → (2, 2)와 (0, 0) → (1, 0) → (1, 1) → (2, 1) → (2, 2)의 2가지입니다. (행과 열은 0부터 셉니다)
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

vector<int> solution(vector<string> maps) {
    const long long MOD = 1000000007;
    int n = maps.size(), m = maps[0].size();
    vector<vector<int>> dist(n, vector<int>(m, -1));
    vector<vector<long long>> cnt(n, vector<long long>(m, 0));  // 더하기 전에 int를 넘을 수 있다
    queue<pair<int, int>> q;
    int er = 0, ec = 0;
    for (int i = 0; i < n; i++)
        for (int j = 0; j < m; j++) {
            if (maps[i][j] == 'S') { dist[i][j] = 0; cnt[i][j] = 1; q.push({i, j}); }
            if (maps[i][j] == 'E') { er = i; ec = j; }
        }
    int dr[] = {1, -1, 0, 0}, dc[] = {0, 0, 1, -1};
    while (!q.empty()) {
        auto [r, c] = q.front(); q.pop();
        for (int k = 0; k < 4; k++) {
            int a = r + dr[k], b = c + dc[k];
            if (a < 0 || b < 0 || a >= n || b >= m || maps[a][b] == '#') continue;
            if (dist[a][b] == -1) {
                dist[a][b] = dist[r][c] + 1;
                cnt[a][b] = cnt[r][c];
                q.push({a, b});
            } else if (dist[a][b] == dist[r][c] + 1) {
                cnt[a][b] = (cnt[a][b] + cnt[r][c]) % MOD;  // 한 칸 앞에서 오는 길의 수를 더한다
            }
        }
    }
    if (dist[er][ec] == -1) return {};
    return {dist[er][ec], (int)cnt[er][ec]};
}
'''

if __name__ == "__main__":
    ex, hid = build_labeled(SET, PID, meta, statement, solution, fast, brute, examples, H, stress, stress_n=4000,
                            brute_limit=lambda a: len(a[0]) * len(a[0][0]) <= 30, validate=validate)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [c["output"] for c in hid])

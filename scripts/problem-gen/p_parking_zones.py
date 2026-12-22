import random
from common import build

SET, PID = "mobility-6", "parking-zones"

def fast(maps, k):
    n, m = len(maps), len(maps[0])
    seen = [[False] * m for _ in range(n)]
    sizes = []
    for i in range(n):
        for j in range(m):
            if maps[i][j] == "." and not seen[i][j]:
                seen[i][j] = True; st = [(i, j)]; cnt = 0
                while st:
                    r, c = st.pop(); cnt += 1
                    for dr, dc in ((1,0),(-1,0),(0,1),(0,-1)):
                        a, b = r + dr, c + dc
                        if 0 <= a < n and 0 <= b < m and maps[a][b] == "." and not seen[a][b]:
                            seen[a][b] = True; st.append((a, b))
                if cnt >= k: sizes.append(cnt)
    return sorted(sizes, reverse=True)

def brute(maps, k):
    # 유니온 파인드로 영역 묶기
    n, m = len(maps), len(maps[0])
    p = list(range(n * m))
    def f(x):
        while p[x] != x: x = p[x]
        return x
    for i in range(n):
        for j in range(m):
            if maps[i][j] != ".": continue
            if i + 1 < n and maps[i + 1][j] == ".": p[f(i * m + j)] = f((i + 1) * m + j)
            if j + 1 < m and maps[i][j + 1] == ".": p[f(i * m + j)] = f(i * m + j + 1)
    cnt = {}
    for i in range(n):
        for j in range(m):
            if maps[i][j] == ".": r = f(i * m + j); cnt[r] = cnt.get(r, 0) + 1
    return sorted([v for v in cnt.values() if v >= k], reverse=True)

def rand_grid(rnd, n, m, pw):
    return ["".join("#" if rnd.random() < pw else "." for _ in range(m)) for _ in range(n)]

def stress(rnd):
    n, m = rnd.randint(1, 6), rnd.randint(1, 6)
    return (rand_grid(rnd, n, m, rnd.random()), rnd.randint(1, 6))

examples = [
    (["..#..", ".##..", "#..##", "...##"], 2),
    (["..#..", ".##..", "#..##", "...##"], 4),
    (["#.#", ".#.", "#.#"], 2),
]
rnd = random.Random(601)
hidden = list(examples)
hidden += [
    (["."], 1), (["#"], 1), (["."], 2), (["...", "...", "..."], 9), (["...", "...", "..."], 10),
    (["." * 100] * 100, 1),
    (["#" * 100] * 100, 1),
    (["".join("." if (i + j) % 2 == 0 else "#" for j in range(100)) for i in range(100)], 1),   # 체스판: 칸마다 따로
    (["".join("." if (i + j) % 2 == 0 else "#" for j in range(100)) for i in range(100)], 2),
]
# 지그재그 한 줄 길 (재귀 DFS 깊이가 깊어지는 경우)
g = []
for i in range(100):
    if i % 2 == 0: g.append("." * 100)
    elif i % 4 == 1: g.append("#" * 99 + ".")
    else: g.append("." + "#" * 99)
hidden.append((g, 5000))
for (n, m, pw, k) in [(5, 5, 0.4, 1), (10, 20, 0.45, 2), (30, 30, 0.4, 3), (50, 80, 0.42, 5), (100, 100, 0.4, 1),
                      (100, 100, 0.45, 10), (100, 100, 0.3, 1), (100, 100, 0.55, 2), (77, 100, 0.41, 50)]:
    hidden.append((rand_grid(rnd, n, m, pw), k))
for _c in hidden:
    g, k = _c
    assert 1 <= len(g) <= 100 and all(1 <= len(r) <= 100 and len(r) == len(g[0]) for r in g) and 1 <= k <= 10000

meta = {"title": "주차 구역 나누기", "tags": ["DFS", "격자 탐색"], "score": 100, "timeLimitSec": 10,
        "signature": {"returnType": "vector<int>", "name": "solution",
                      "params": [{"name": "maps", "type": "vector<string>"}, {"name": "k", "type": "int"}]}}

statement = r'''
## 문제 설명

대형 주차장의 빈 공간을 주차 구역으로 나누려고 합니다. 주차장 지도는 문자열 배열 `maps`로 주어지며, `.`은 빈 공간, `#`은 기둥이나 벽입니다.

상, 하, 좌, 우로 이어진 빈 공간들은 하나의 **구역**입니다. 구역의 **크기**는 그 구역에 속한 빈 칸의 개수입니다.

크기가 `k` **이상**인 구역들의 크기를 **큰 순서대로** 배열에 담아 return 하도록 solution 함수를 완성해 주세요. 그런 구역이 없다면 빈 배열을 return 합니다.

## 제한사항

- 1 ≤ `maps`의 길이 ≤ 100
- 1 ≤ `maps[i]`의 길이 ≤ 100, 모든 `maps[i]`의 길이는 같습니다.
- `maps[i]`는 `.`과 `#`으로만 이루어져 있습니다.
- 1 ≤ `k` ≤ 10,000

## 입출력 예

| maps | k | result |
|---|---|---|
| ["..#..", ".##..", "#..##", "...##"] | 2 | [5, 4, 3] |
| ["..#..", ".##..", "#..##", "...##"] | 4 | [5, 4] |
| ["#.#", ".#.", "#.#"] | 2 | [] |

## 입출력 예 설명

**입출력 예 #1**

- 왼쪽 위 구역은 (0, 0), (0, 1), (1, 0)의 3칸, 오른쪽 위 구역은 (0, 3), (0, 4), (1, 3), (1, 4)의 4칸, 아래 구역은 (2, 1), (2, 2), (3, 0), (3, 1), (3, 2)의 5칸입니다. (행과 열은 0부터 셉니다)
- 모두 크기가 2 이상이므로 큰 순서대로 [5, 4, 3]입니다.

**입출력 예 #2**

- 같은 지도에서 크기가 4 이상인 구역은 5칸, 4칸 구역뿐입니다.

**입출력 예 #3**

- 빈 칸 4개가 대각선으로만 붙어 있어 모두 크기 1인 구역입니다. 크기 2 이상인 구역이 없으므로 빈 배열을 return 합니다.
'''

solution = r'''
#include <bits/stdc++.h>
using namespace std;

vector<int> solution(vector<string> maps, int k) {
    int n = maps.size(), m = maps[0].size();
    vector<vector<bool>> seen(n, vector<bool>(m, false));
    vector<int> sizes;
    int dr[] = {1, -1, 0, 0}, dc[] = {0, 0, 1, -1};
    for (int i = 0; i < n; i++)
        for (int j = 0; j < m; j++) {
            if (maps[i][j] != '.' || seen[i][j]) continue;
            // 스택으로 DFS (재귀가 깊어지는 것을 피함)
            int cnt = 0;
            stack<pair<int, int>> st;
            st.push({i, j});
            seen[i][j] = true;
            while (!st.empty()) {
                auto [r, c] = st.top(); st.pop();
                cnt++;
                for (int d = 0; d < 4; d++) {
                    int a = r + dr[d], b = c + dc[d];
                    if (a < 0 || b < 0 || a >= n || b >= m || maps[a][b] != '.' || seen[a][b]) continue;
                    seen[a][b] = true;
                    st.push({a, b});
                }
            }
            if (cnt >= k) sizes.push_back(cnt);
        }
    sort(sizes.rbegin(), sizes.rend());
    return sizes;
}
'''

if __name__ == "__main__":
    ex, hid = build(SET, PID, meta, statement, solution, fast, brute, examples, hidden, stress, stress_n=4000)
    print("examples:", [c["output"] for c in ex])
    print("hidden:", [str(c["output"])[:30] for c in hid[3:14]])

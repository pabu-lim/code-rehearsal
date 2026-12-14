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

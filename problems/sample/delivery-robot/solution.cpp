#include <bits/stdc++.h>
using namespace std;

int solution(vector<string> maps) {
    int n = maps.size(), m = maps[0].size();
    vector<vector<int>> d(n, vector<int>(m, -1));
    queue<pair<int,int>> q;
    for (int i = 0; i < n; i++) for (int j = 0; j < m; j++)
        if (maps[i][j] == 'S') { d[i][j] = 0; q.push({i, j}); }
    int dx[] = {1, -1, 0, 0}, dy[] = {0, 0, 1, -1};
    while (!q.empty()) {
        auto [x, y] = q.front(); q.pop();
        if (maps[x][y] == 'E') return d[x][y];
        for (int k = 0; k < 4; k++) {
            int nx = x + dx[k], ny = y + dy[k];
            if (nx < 0 || ny < 0 || nx >= n || ny >= m) continue;
            if (maps[nx][ny] == '#' || d[nx][ny] != -1) continue;
            d[nx][ny] = d[x][y] + 1;
            q.push({nx, ny});
        }
    }
    return -1;
}

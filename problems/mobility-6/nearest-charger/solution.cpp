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

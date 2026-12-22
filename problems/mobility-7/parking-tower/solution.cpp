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

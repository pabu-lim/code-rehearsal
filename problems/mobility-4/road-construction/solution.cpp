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

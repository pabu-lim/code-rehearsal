#include <bits/stdc++.h>
using namespace std;

int solution(vector<string> maps) {
    int n = maps.size(), m = maps[0].size();
    vector<pair<int, int>> pts;  // 0번: 출발지, 1번~: 배달지
    for (int i = 0; i < n; i++)
        for (int j = 0; j < m; j++)
            if (maps[i][j] == 'S') pts.insert(pts.begin(), {i, j});
            else if (maps[i][j] == 'D') pts.push_back({i, j});
    int k = pts.size();
    // 각 지점에서 BFS로 다른 지점까지의 거리
    vector<vector<int>> dist(k, vector<int>(k, -1));
    int dr[] = {1, -1, 0, 0}, dc[] = {0, 0, 1, -1};
    for (int s = 0; s < k; s++) {
        vector<vector<int>> d(n, vector<int>(m, -1));
        queue<pair<int, int>> q;
        d[pts[s].first][pts[s].second] = 0;
        q.push(pts[s]);
        while (!q.empty()) {
            auto [r, c] = q.front(); q.pop();
            for (int t = 0; t < 4; t++) {
                int a = r + dr[t], b = c + dc[t];
                if (a < 0 || b < 0 || a >= n || b >= m || maps[a][b] == '#' || d[a][b] != -1) continue;
                d[a][b] = d[r][c] + 1;
                q.push({a, b});
            }
        }
        for (int t = 0; t < k; t++) dist[s][t] = d[pts[t].first][pts[t].second];
    }
    for (int t = 1; t < k; t++)
        if (dist[0][t] == -1) return -1;
    // 배달지 방문 순서를 모두 시도 (최대 8! = 40,320가지)
    vector<int> order;
    for (int t = 1; t < k; t++) order.push_back(t);
    int best = INT_MAX;
    do {
        int total = 0, cur = 0;
        for (int p : order) { total += dist[cur][p]; cur = p; }
        best = min(best, total);
    } while (next_permutation(order.begin(), order.end()));
    return best;
}

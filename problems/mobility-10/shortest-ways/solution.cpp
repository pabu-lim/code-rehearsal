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

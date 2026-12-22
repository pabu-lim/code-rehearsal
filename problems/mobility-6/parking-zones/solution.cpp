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

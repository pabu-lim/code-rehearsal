#include <bits/stdc++.h>
using namespace std;

int solution(int n, vector<vector<int>> roads, int k) {
    vector<vector<pair<int, int>>> adj(n + 1);
    for (auto& r : roads) {
        adj[r[0]].push_back({r[1], r[2]});
        adj[r[1]].push_back({r[0], r[2]});
    }
    const long long INF = LLONG_MAX;
    // dist[v][j]: 패스를 j장 써서 v에 도착하는 최소 시간
    vector<vector<long long>> dist(n + 1, vector<long long>(k + 1, INF));
    priority_queue<tuple<long long, int, int>, vector<tuple<long long, int, int>>, greater<>> pq;
    dist[1][0] = 0;
    pq.push({0, 1, 0});
    while (!pq.empty()) {
        auto [d, u, used] = pq.top(); pq.pop();
        if (d > dist[u][used]) continue;
        for (auto [v, t] : adj[u]) {
            if (d + t < dist[v][used]) {
                dist[v][used] = d + t;
                pq.push({d + t, v, used});
            }
            if (used < k && d + t / 2 < dist[v][used + 1]) {
                dist[v][used + 1] = d + t / 2;
                pq.push({d + t / 2, v, used + 1});
            }
        }
    }
    long long ans = *min_element(dist[n].begin(), dist[n].end());
    return ans == INF ? -1 : (int)ans;
}

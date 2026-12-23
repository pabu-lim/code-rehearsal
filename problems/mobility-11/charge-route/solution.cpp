#include <bits/stdc++.h>
using namespace std;

long long solution(int n, vector<vector<int>> roads, vector<vector<int>> chargers) {
    vector<vector<pair<int, int>>> adj(n + 1);
    for (auto& r : roads) {
        adj[r[0]].push_back({r[1], r[2]});
        adj[r[1]].push_back({r[0], r[2]});
    }
    vector<long long> chargeTime(n + 1, -1);
    for (auto& c : chargers) chargeTime[c[0]] = c[1];

    // dist[v][s]: v번 교차로에 충전 상태 s(0: 아직, 1: 충전함)로 있을 때의 최소 시간
    const long long INF = LLONG_MAX;
    vector<array<long long, 2>> dist(n + 1, {INF, INF});
    priority_queue<tuple<long long, int, int>, vector<tuple<long long, int, int>>, greater<>> pq;
    dist[1][0] = 0;
    pq.push({0, 1, 0});
    while (!pq.empty()) {
        auto [d, u, s] = pq.top(); pq.pop();
        if (d > dist[u][s]) continue;
        if (u == n && s == 1) return d;
        if (s == 0 && chargeTime[u] >= 0 && d + chargeTime[u] < dist[u][1]) {  // 여기서 충전
            dist[u][1] = d + chargeTime[u];
            pq.push({dist[u][1], u, 1});
        }
        for (auto [v, w] : adj[u]) {
            if (d + w < dist[v][s]) {  // 거리 합은 int를 넘을 수 있다
                dist[v][s] = d + w;
                pq.push({dist[v][s], v, s});
            }
        }
    }
    return -1;
}

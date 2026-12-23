#include <bits/stdc++.h>
using namespace std;

long long solution(int n, vector<vector<int>> lines, int t0) {
    vector<vector<array<long long, 4>>> adj(n + 1);  // (도착 정류장, first, interval, travel)
    for (auto& l : lines) adj[l[0]].push_back({l[1], l[2], l[3], l[4]});
    const long long INF = LLONG_MAX;
    vector<long long> dist(n + 1, INF);  // 도착 시각은 int를 넘을 수 있다
    priority_queue<pair<long long, int>, vector<pair<long long, int>>, greater<>> pq;
    dist[1] = t0;
    pq.push({t0, 1});
    while (!pq.empty()) {
        auto [t, u] = pq.top(); pq.pop();
        if (t > dist[u]) continue;
        if (u == n) return t;
        for (auto& [v, first, iv, travel] : adj[u]) {
            // t분 이후(포함) 첫 출발 시각
            long long dep = t <= first ? first : first + (t - first + iv - 1) / iv * iv;
            long long arr = dep + travel;
            if (arr < dist[v]) {
                dist[v] = arr;
                pq.push({arr, (int)v});
            }
        }
    }
    return -1;
}

#include <bits/stdc++.h>
using namespace std;

int solution(vector<vector<int>> routes, int source, int target) {
    if (source == target) return 0;
    // 정류장 → 지나는 노선 목록. 노선 단위로 BFS (각 노선은 한 번만 펼친다)
    unordered_map<int, vector<int>> byStop;
    for (int i = 0; i < (int)routes.size(); i++)
        for (int s : routes[i]) byStop[s].push_back(i);
    vector<bool> usedRoute(routes.size(), false);
    unordered_set<int> seen = {source};
    queue<pair<int, int>> q;
    q.push({source, 0});
    while (!q.empty()) {
        auto [s, d] = q.front(); q.pop();
        auto it = byStop.find(s);
        if (it == byStop.end()) continue;
        for (int r : it->second) {
            if (usedRoute[r]) continue;
            usedRoute[r] = true;
            for (int s2 : routes[r]) {
                if (s2 == target) return d + 1;
                if (seen.insert(s2).second) q.push({s2, d + 1});
            }
        }
    }
    return -1;
}

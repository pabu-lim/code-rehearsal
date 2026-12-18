#include <bits/stdc++.h>
using namespace std;

long long solution(int L, vector<vector<int>> stations, int C) {
    sort(stations.begin(), stations.end());
    stations.push_back({L, 0});  // 도착 지점
    const long long INF = LLONG_MAX / 4;
    // dp[f]: 현재 충전소에 배터리 f로 도착했을 때까지의 최소 비용 (비용은 최대 100억이라 long long)
    vector<long long> dp(C + 1, INF);
    dp[0] = 0;
    int n = stations.size() - 1;
    for (int i = 0; i < n; i++) {
        // 1km씩 충전
        for (int f = 1; f <= C; f++) dp[f] = min(dp[f], dp[f - 1] + stations[i][1]);
        // 다음 지점으로 이동
        int gap = stations[i + 1][0] - stations[i][0];
        vector<long long> next(C + 1, INF);
        for (int f = gap; f <= C; f++) next[f - gap] = dp[f];
        dp = next;
    }
    long long ans = *min_element(dp.begin(), dp.end());
    return ans >= INF ? -1 : ans;
}

#include <bits/stdc++.h>
using namespace std;

long long solution(vector<int> days, int single, vector<vector<int>> passes) {
    sort(days.begin(), days.end());
    int n = days.size();
    // dp[i]: i번째 여행 날부터 끝까지 덮는 최소 비용 (합계는 int를 넘을 수 있다)
    vector<long long> dp(n + 1, 0);
    for (int i = n - 1; i >= 0; i--) {
        long long best = (long long)single + dp[i + 1];
        for (auto& p : passes) {
            // 정기권은 여행하는 날 사는 것이 가장 유리하다. 덮는 마지막 날: 약 20억까지 가능
            long long lastDay = (long long)days[i] + p[0] - 1;
            int j = upper_bound(days.begin() + i, days.end(), lastDay) - days.begin();
            best = min(best, p[1] + dp[j]);
        }
        dp[i] = best;
    }
    return dp[0];
}

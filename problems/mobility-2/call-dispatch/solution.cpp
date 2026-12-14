#include <bits/stdc++.h>
using namespace std;

long long solution(vector<vector<int>> calls, int rest) {
    sort(calls.begin(), calls.end(), [](auto& a, auto& b) { return a[1] < b[1]; });
    int n = calls.size();
    vector<int> ends(n);
    for (int i = 0; i < n; i++) ends[i] = calls[i][1];
    vector<long long> dp(n + 1, 0);  // dp[i]: 끝나는 시각 순으로 앞 i개 콜까지 봤을 때 최대 수익
    for (int i = 0; i < n; i++) {
        // end + rest <= start 인 콜의 개수
        int j = upper_bound(ends.begin(), ends.begin() + i, calls[i][0] - rest) - ends.begin();
        dp[i + 1] = max(dp[i], dp[j] + calls[i][2]);
    }
    return dp[n];
}

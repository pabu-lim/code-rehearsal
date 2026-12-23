#include <bits/stdc++.h>
using namespace std;

long long solution(int n, vector<vector<int>> stands) {
    long long capacity = 0, hi = 0;
    for (auto& s : stands) {
        capacity += s[1];
        hi = max(hi, (long long)s[0] * s[1]);  // 마지막 배차 시각: 최대 10^18
    }
    if (capacity < n) return -1;
    // T분까지 떠난 승객 수 = 승차장마다 min(c, T / t)
    auto served = [&](long long T) {
        long long cnt = 0;
        for (auto& s : stands) {
            cnt += min<long long>(s[1], T / s[0]);
            if (cnt >= n) break;
        }
        return cnt;
    };
    long long lo = 0;
    while (lo < hi) {
        long long mid = lo + (hi - lo) / 2;
        if (served(mid) >= n) hi = mid;
        else lo = mid + 1;
    }
    return lo;
}

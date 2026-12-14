#include <bits/stdc++.h>
using namespace std;

int solution(int L, vector<int> stations, int k) {
    vector<int> pts = {0};
    sort(stations.begin(), stations.end());
    pts.insert(pts.end(), stations.begin(), stations.end());
    pts.push_back(L);
    int lo = 0, hi = L;
    for (size_t i = 1; i < pts.size(); i++) lo = max(lo, pts[i] - pts[i - 1]);
    // 용량 X로 k번 이하 충전해 갈 수 있는가 (갈 수 있을 때까지 가다가 충전)
    auto ok = [&](int X) {
        int cnt = 0, cur = 0;
        for (size_t i = 1; i < pts.size(); i++) {
            if (pts[i] - cur > X) { cur = pts[i - 1]; cnt++; }
        }
        return cnt <= k;
    };
    while (lo < hi) {
        int mid = lo + (hi - lo) / 2;
        if (ok(mid)) hi = mid; else lo = mid + 1;
    }
    return lo;
}

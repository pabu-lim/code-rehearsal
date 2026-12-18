#include <bits/stdc++.h>
using namespace std;

vector<int> solution(int k, vector<vector<int>> requests) {
    int n = requests.size();
    vector<int> order(n);
    iota(order.begin(), order.end(), 0);
    stable_sort(order.begin(), order.end(), [&](int a, int b) { return requests[a][0] < requests[b][0]; });

    priority_queue<int, vector<int>, greater<int>> freeTaxi;  // 비어 있는 택시 번호
    for (int i = 1; i <= k; i++) freeTaxi.push(i);
    // (다시 비는 시각, 번호) — 시각이 int를 넘을 수 있다
    priority_queue<pair<long long, int>, vector<pair<long long, int>>, greater<>> busy;
    vector<int> cnt(k + 1, 0);
    long long clock = 0;
    for (int i : order) {
        long long now = max<long long>(requests[i][0], clock);
        while (!busy.empty() && busy.top().first <= now) { freeTaxi.push(busy.top().second); busy.pop(); }
        if (freeTaxi.empty()) {
            now = busy.top().first;
            while (!busy.empty() && busy.top().first <= now) { freeTaxi.push(busy.top().second); busy.pop(); }
        }
        int taxi = freeTaxi.top(); freeTaxi.pop();
        cnt[taxi]++;
        busy.push({now + requests[i][1], taxi});
        clock = now;
    }
    return vector<int>(cnt.begin() + 1, cnt.end());
}

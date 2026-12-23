#include <bits/stdc++.h>
using namespace std;

vector<int> solution(int c, vector<vector<int>> cars, int maxWait) {
    int n = cars.size();
    vector<int> order(n);
    iota(order.begin(), order.end(), 0);
    sort(order.begin(), order.end(), [&](int a, int b) {
        return cars[a][0] != cars[b][0] ? cars[a][0] < cars[b][0] : a < b;
    });
    priority_queue<long long, vector<long long>, greater<>> ends;  // 충전이 끝나는 시각
    // 대기열: (충전 시간, 도착 시각, 번호)가 작은 차부터
    priority_queue<tuple<int, int, int>, vector<tuple<int, int, int>>, greater<>> waiting;
    vector<long long> wait(n, 0);  // 대기 시간은 int를 넘을 수 있다
    long long t = 0;
    int i = 0;
    while (i < n || !waiting.empty()) {
        if (!waiting.empty()) t = max(t, ends.top());           // 충전기가 모두 찼다 → 가장 빠른 종료 시각으로
        else t = max(t, (long long)cars[order[i]][0]);          // 기다리는 차가 없다 → 다음 도착 시각으로
        while (!ends.empty() && ends.top() <= t) ends.pop();     // 끝난 충전기를 먼저 비운다
        while (i < n && cars[order[i]][0] <= t) {                // 그다음 도착한 차를 대기열에
            int k = order[i++];
            waiting.push({cars[k][1], cars[k][0], k});
        }
        while (!waiting.empty() && (int)ends.size() < c) {       // 빈 충전기에 배정
            auto [d, a, k] = waiting.top(); waiting.pop();
            wait[k] = t - a;
            ends.push(t + d);
        }
    }
    vector<int> answer;
    for (int k = 0; k < n; k++)
        if (wait[k] > maxWait) answer.push_back(k + 1);
    return answer;
}

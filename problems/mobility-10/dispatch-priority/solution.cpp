#include <bits/stdc++.h>
using namespace std;

vector<int> solution(vector<vector<int>> requests, int maxDistance, int m) {
    vector<vector<int>> ok;
    for (auto& r : requests)
        if (r[2] <= maxDistance) ok.push_back(r);
    sort(ok.begin(), ok.end(), [](const vector<int>& a, const vector<int>& b) {
        long long pa = (long long)a[1] * a[3], pb = (long long)b[1] * b[3];  // 곱이 int를 넘을 수 있다
        if (pa != pb) return pa > pb;
        if (a[2] != b[2]) return a[2] < b[2];
        return a[0] < b[0];
    });
    vector<int> answer;
    for (int i = 0; i < (int)ok.size() && i < m; i++) answer.push_back(ok[i][0]);
    return answer;
}

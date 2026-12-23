#include <bits/stdc++.h>
using namespace std;

long long solution(vector<string> trips) {
    unordered_map<string, long long> cnt;
    for (const string& t : trips) {
        vector<string> stops;
        stringstream ss(t);
        string s;
        while (getline(ss, s, '-')) stops.push_back(s);
        string fwd, bwd;
        for (size_t i = 0; i < stops.size(); i++) {
            fwd += (i ? "-" : "") + stops[i];
            bwd += (i ? "-" : "") + stops[stops.size() - 1 - i];
        }
        cnt[min(fwd, bwd)]++;  // 정방향·역방향 중 작은 쪽을 대표로
    }
    long long answer = 0;
    for (auto& [key, c] : cnt) answer += c * (c - 1) / 2;  // c가 크면 int로는 넘친다
    return answer;
}

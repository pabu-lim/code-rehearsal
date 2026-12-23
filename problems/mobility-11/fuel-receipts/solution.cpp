#include <bits/stdc++.h>
using namespace std;

// "45", "45.0", "45.5" → 0.1리터 단위 정수
long long toTenths(const string& s) {
    size_t dot = s.find('.');
    if (dot == string::npos) return stoll(s) * 10;
    return stoll(s.substr(0, dot)) * 10 + (s[dot + 1] - '0');
}

vector<string> solution(vector<string> receipts, string month, long long budget) {
    map<string, long long> total;  // 합계는 int를 넘을 수 있다
    for (const string& r : receipts) {
        vector<string> f;
        stringstream ss(r);
        string part;
        while (getline(ss, part, '|')) f.push_back(part);
        if (f[0].substr(0, 7) != month) continue;  // 연도까지 같아야 한다
        total[f[1]] += toTenths(f[2]) * stoll(f[3]) / 10;  // 1원 미만 버림
    }
    vector<pair<long long, string>> v;
    for (auto& [car, sum] : total)
        if (sum > budget) v.push_back({-sum, car});
    sort(v.begin(), v.end());
    vector<string> answer;
    for (auto& [neg, car] : v) answer.push_back(car);
    return answer;
}

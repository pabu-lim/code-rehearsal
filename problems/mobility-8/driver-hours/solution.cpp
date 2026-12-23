#include <bits/stdc++.h>
using namespace std;

const int DAYS[12] = {31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31};  // 2027년

long long toSec(const string& md, const string& hms) {
    int m = stoi(md.substr(0, 2)), d = stoi(md.substr(3, 2));
    int h = stoi(hms.substr(0, 2)), mi = stoi(hms.substr(3, 2)), s = stoi(hms.substr(6, 2));
    long long day = d - 1;
    for (int i = 0; i < m - 1; i++) day += DAYS[i];
    return ((day * 24 + h) * 60 + mi) * 60 + s;
}

vector<string> solution(vector<string> logs, int limitHours) {
    map<string, long long> total;  // 합계는 int를 넘을 수 있다
    for (const string& r : logs) {
        stringstream ss(r);
        string name, d1, t1, d2, t2;
        ss >> name >> d1 >> t1 >> d2 >> t2;
        total[name] += toSec(d2, t2) - toSec(d1, t1);
    }
    long long limit = (long long)limitHours * 3600;  // 곱셈도 int를 넘을 수 있다
    vector<pair<long long, string>> v;
    for (auto& [name, sec] : total)
        if (sec >= limit) v.push_back({-sec, name});
    sort(v.begin(), v.end());
    vector<string> answer;
    for (auto& [neg, name] : v) {
        long long sec = -neg;
        char buf[64];
        snprintf(buf, sizeof buf, "%02lld:%02lld:%02lld", sec / 3600, sec % 3600 / 60, sec % 60);
        answer.push_back(name + " " + buf);
    }
    return answer;
}

#include <bits/stdc++.h>
using namespace std;

vector<string> solution(vector<string> records) {
    map<string, long long> total;
    for (const string& r : records) {
        stringstream ss(r);
        string name, t;
        int d;
        ss >> name >> t >> d;
        long long fare = 4000;
        if (d > 2000) fare += (long long)((d - 2000 + 149) / 150) * 100;
        int m = stoi(t.substr(0, 2)) * 60 + stoi(t.substr(3, 2));
        if (m >= 22 * 60 || m < 4 * 60) fare = fare * 12 / 10 / 100 * 100;
        total[name] += fare;
    }
    vector<pair<long long, string>> v;
    for (auto& [name, f] : total) v.push_back({-f, name});
    sort(v.begin(), v.end());
    vector<string> answer;
    for (auto& [f, name] : v) answer.push_back(name + " " + to_string(-f));
    return answer;
}

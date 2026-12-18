#include <bits/stdc++.h>
using namespace std;

int toSec(const string& s) {
    return stoi(s.substr(0, 2)) * 3600 + stoi(s.substr(3, 2)) * 60 + stoi(s.substr(6, 2));
}

vector<string> solution(vector<string> records, int length, int limit) {
    unordered_map<string, int> entered;
    set<string> caught;
    for (const string& r : records) {
        stringstream ss(r);
        string t, car, kind;
        ss >> t >> car >> kind;
        if (kind == "IN") {
            entered[car] = toSec(t);
        } else {
            long long d = toSec(t) - entered[car];
            // 평균 속도 = (length / 1000) / (d / 3600) > limit  ⇔  length * 3600 > limit * 1000 * d
            if ((long long)length * 3600 > (long long)limit * 1000 * d) caught.insert(car);
        }
    }
    return vector<string>(caught.begin(), caught.end());
}

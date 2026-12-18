#include <bits/stdc++.h>
using namespace std;

int toMin(const string& s) { return stoi(s.substr(0, 2)) * 60 + stoi(s.substr(3, 2)); }

vector<string> solution(vector<string> buses, string now) {
    int t = toMin(now);
    vector<pair<int, string>> board;
    for (const string& b : buses) {
        stringstream ss(b);
        string route, first, last;
        int iv;
        ss >> route >> first >> last >> iv;
        int f = toMin(first), l = toMin(last);
        int next = f;
        if (t > f) next = f + (t - f + iv - 1) / iv * iv;
        if (next <= l) board.push_back({next - t, route});
    }
    sort(board.begin(), board.end());
    vector<string> answer;
    for (auto& [d, route] : board)
        answer.push_back(route + " " + (d == 0 ? string("곧 도착") : to_string(d) + "분"));
    return answer;
}

#include <bits/stdc++.h>
using namespace std;

vector<int> solution(vector<vector<int>> kickboards, vector<vector<int>> users, int minBattery) {
    int n = kickboards.size();
    vector<bool> taken(n, false);
    vector<int> answer;
    for (auto& u : users) {
        int best = -1;
        long long bestDist = 0;  // 거리는 최대 40억이라 int를 넘는다
        for (int i = 0; i < n; i++) {
            if (taken[i] || kickboards[i][2] < minBattery) continue;
            long long d = llabs((long long)kickboards[i][0] - u[0]) + llabs((long long)kickboards[i][1] - u[1]);
            if (best == -1 || d < bestDist || (d == bestDist && kickboards[i][2] > kickboards[best][2])) {
                best = i;
                bestDist = d;
            }
        }
        if (best == -1) answer.push_back(0);
        else { taken[best] = true; answer.push_back(best + 1); }
    }
    return answer;
}

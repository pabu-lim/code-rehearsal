#include <bits/stdc++.h>
using namespace std;

vector<vector<int>> solution(vector<int> speeds, int limit, int t, int g) {
    int n = speeds.size();
    vector<vector<int>> merged;
    for (int i = 0; i < n; ) {
        if (speeds[i] <= limit) { i++; continue; }
        int j = i;
        while (j + 1 < n && speeds[j + 1] > limit) j++;
        if (!merged.empty() && i - merged.back()[1] - 1 <= g) merged.back()[1] = j;
        else merged.push_back({i, j});
        i = j + 1;
    }
    vector<vector<int>> answer;
    for (auto& seg : merged)
        if (seg[1] - seg[0] + 1 >= t) answer.push_back(seg);
    return answer;
}

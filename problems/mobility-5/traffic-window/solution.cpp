#include <bits/stdc++.h>
using namespace std;

vector<int> solution(vector<int> counts, long long K) {
    int n = counts.size();
    vector<int> answer = {-1, -1};
    long long sum = 0;  // 합은 최대 100억이라 int를 넘는다
    int s = 0;
    for (int e = 0; e < n; e++) {
        sum += counts[e];
        // 앞쪽을 빼도 K 이상이면 줄인다 (원소가 0 이상이라 투 포인터가 성립)
        while (s < e && sum - counts[s] >= K) sum -= counts[s++];
        if (sum >= K && (answer[0] == -1 || e - s < answer[1] - answer[0])) answer = {s, e};
    }
    return answer;
}

#include <bits/stdc++.h>
using namespace std;

double solution(vector<int> scores, int k) {
    sort(scores.rbegin(), scores.rend());
    long long sum = 0;
    for (int i = 0; i < k; i++) sum += scores[i];
    return (double)sum / k;
}

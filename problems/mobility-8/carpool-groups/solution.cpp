#include <bits/stdc++.h>
using namespace std;

vector<int> parent, sz;
int findRoot(int x) {
    while (parent[x] != x) { parent[x] = parent[parent[x]]; x = parent[x]; }
    return x;
}

vector<long long> solution(int n, vector<int> fares, vector<vector<int>> pairs, int k) {
    parent.resize(n + 1);
    sz.assign(n + 1, 1);
    iota(parent.begin(), parent.end(), 0);
    vector<long long> total(n + 1, 0);  // 그룹 요금 합은 int를 넘을 수 있다
    for (int i = 1; i <= n; i++) total[i] = fares[i - 1];
    for (auto& pr : pairs) {
        int a = findRoot(pr[0]), b = findRoot(pr[1]);
        if (a == b) continue;
        if (sz[a] < sz[b]) swap(a, b);
        parent[b] = a;
        sz[a] += sz[b];
        total[a] += total[b];
    }
    vector<long long> answer;
    for (int v = 1; v <= n; v++)
        if (findRoot(v) == v && sz[v] >= k) answer.push_back(total[v]);
    sort(answer.rbegin(), answer.rend());
    return answer;
}

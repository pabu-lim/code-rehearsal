#include <bits/stdc++.h>
using namespace std;

vector<int> parent;
int findRoot(int x) {
    while (parent[x] != x) { parent[x] = parent[parent[x]]; x = parent[x]; }
    return x;
}
bool unite(int a, int b) {
    a = findRoot(a); b = findRoot(b);
    if (a == b) return false;
    parent[a] = b;
    return true;
}

long long solution(int n, vector<vector<int>> links, vector<vector<int>> costs) {
    parent.assign(n + 1, 0);
    iota(parent.begin(), parent.end(), 0);
    int groups = n;
    for (auto& l : links)
        if (unite(l[0], l[1])) groups--;
    sort(costs.begin(), costs.end(), [](auto& a, auto& b) { return a[2] < b[2]; });
    long long total = 0;
    for (auto& c : costs)
        if (unite(c[0], c[1])) { total += c[2]; groups--; }
    return groups == 1 ? total : -1;
}

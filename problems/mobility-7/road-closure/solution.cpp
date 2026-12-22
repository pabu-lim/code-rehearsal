#include <bits/stdc++.h>
using namespace std;

vector<int> solution(int n, vector<vector<int>> roads, vector<int> closed) {
    vector<bool> shut(roads.size() + 1, false);
    for (int c : closed) shut[c] = true;  // 도로 번호는 1부터
    vector<vector<int>> adj(n + 1);
    for (int i = 0; i < (int)roads.size(); i++) {
        if (shut[i + 1]) continue;
        adj[roads[i][0]].push_back(roads[i][1]);
        adj[roads[i][1]].push_back(roads[i][0]);
    }
    vector<bool> seen(n + 1, false);
    stack<int> st;
    st.push(1);
    seen[1] = true;
    while (!st.empty()) {
        int u = st.top(); st.pop();
        for (int v : adj[u])
            if (!seen[v]) { seen[v] = true; st.push(v); }
    }
    vector<int> answer;
    for (int v = 1; v <= n; v++)
        if (!seen[v]) answer.push_back(v);
    return answer;
}

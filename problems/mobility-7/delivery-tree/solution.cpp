#include <bits/stdc++.h>
using namespace std;

int solution(int n, vector<vector<int>> edges, vector<int> deliveries) {
    vector<vector<int>> adj(n + 1);
    for (auto& e : edges) { adj[e[0]].push_back(e[1]); adj[e[1]].push_back(e[0]); }
    // 1번에서 DFS (스택 사용): 부모, 깊이, 방문 순서
    vector<int> parent(n + 1, 0), depth(n + 1, 0), order;
    vector<bool> seen(n + 1, false);
    stack<int> st;
    st.push(1);
    seen[1] = true;
    while (!st.empty()) {
        int u = st.top(); st.pop();
        order.push_back(u);
        for (int v : adj[u])
            if (!seen[v]) { seen[v] = true; parent[v] = u; depth[v] = depth[u] + 1; st.push(v); }
    }
    vector<bool> need(n + 1, false);
    for (int d : deliveries) need[d] = true;
    // 서브트리에 배달지가 있는 간선은 반드시 지난다. 마지막 배달지에서 끝나므로
    // (지나야 하는 간선 수) × 2 에서 가장 깊은 배달지까지의 거리를 뺀다.
    int used = 0;
    for (int i = n - 1; i >= 0; i--) {
        int u = order[i];
        if (u != 1 && need[u]) { used++; need[parent[u]] = true; }
    }
    int far = 0;
    for (int d : deliveries) far = max(far, depth[d]);
    return 2 * used - far;
}

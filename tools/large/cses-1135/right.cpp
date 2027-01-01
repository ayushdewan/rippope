#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    if (!(cin >> n >> q)) return 0;
    vector<vector<int>> adj(n + 1);
    for (int i = 0; i < n - 1; ++i) {
        int a, b;
        cin >> a >> b;
        adj[a].push_back(b);
        adj[b].push_back(a);
    }

    // Iterative BFS to compute parent, depth, and order (top-down)
    vector<int> parent(n + 1, 0), depth(n + 1, 0), order;
    order.reserve(n);
    order.push_back(1);
    parent[1] = 0;
    for (int i = 0; i < n; ++i) {
        int u = order[i];
        for (int v : adj[u]) {
            if (v == parent[u]) continue;
            parent[v] = u;
            depth[v] = depth[u] + 1;
            order.push_back(v);
        }
    }

    // Heavy-Light Decomposition for O(log n) LCA
    vector<int> sz(n + 1, 1), heavy(n + 1, 0);
    for (int i = n - 1; i >= 0; --i) {
        int u = order[i];
        int p = parent[u];
        if (p) {
            sz[p] += sz[u];
            if (sz[u] > sz[heavy[p]]) heavy[p] = u;
        }
    }
    vector<int> head(n + 1, 0);
    for (int u : order) {
        if (head[u] == 0) head[u] = u;
        if (heavy[u]) head[heavy[u]] = head[u];
    }

    auto lca = [&](int u, int v) {
        while (head[u] != head[v]) {
            if (depth[head[u]] < depth[head[v]]) swap(u, v);
            u = parent[head[u]];
        }
        return depth[u] < depth[v] ? u : v;
    };

    while (q--) {
        int a, b;
        cin >> a >> b;
        int c = lca(a, b);
        cout << depth[a] + depth[b] - 2 * depth[c] << '\n';
    }
    return 0;
}

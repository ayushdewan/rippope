#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    vector<vector<int>> g(n + 1);
    for (int i = 0; i < n - 1; ++i) {
        int a, b;
        cin >> a >> b;
        g[a].push_back(b);
        g[b].push_back(a);
    }
    vector<int> parent(n + 1, 0), order;
    order.reserve(n);
    order.push_back(1);
    parent[1] = -1;
    for (int i = 0; i < n; ++i) {
        int u = order[i];
        for (int v : g[u]) {
            if (v == parent[u]) continue;
            parent[v] = u;
            order.push_back(v);
        }
    }
    vector<int> sz(n + 1, 1), max_sub(n + 1, 0);
    for (int i = n - 1; i >= 0; --i) {
        int u = order[i];
        int p = parent[u];
        if (p != -1) {
            sz[p] += sz[u];
            if (sz[u] > max_sub[p]) max_sub[p] = sz[u];
        }
    }
    int limit = n / 2;
    for (int u = 1; u <= n; ++u) {
        int worst = max(max_sub[u], n - sz[u]);
        if (worst <= limit) {
            cout << u << '\n';
            return 0;
        }
    }
    return 0;
}

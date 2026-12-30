#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; cin >> n;
    vector<int> a(n + 1), par(n + 1), best(n + 1), order;
    for (int i = 1; i <= n; i++) { cin >> a[i]; a[i] = a[i] ? 1 : -1; }
    vector<vector<int>> g(n + 1);
    for (int i = 1; i < n; i++) { int u, v; cin >> u >> v; g[u].push_back(v); g[v].push_back(u); }
    order.push_back(1);
    for (int i = 0; i < (int)order.size(); i++) {
        int u = order[i];
        for (int v : g[u]) if (v != par[u]) { par[v] = u; order.push_back(v); }
    }
    for (int i = n - 1; i >= 0; i--) {
        int u = order[i]; best[u] += a[u];
        if (i) best[par[u]] += max(0, best[u]);
    }
    vector<int> res = best;
    for (int i = 1; i < n; i++) {
        int u = order[i], up = res[par[u]] - max(0, best[u]);
        res[u] = best[u] + max(0, up);
    }
    for (int i = 1; i <= n; i++) cout << res[i] << ' ';
    cout << "\n";
}

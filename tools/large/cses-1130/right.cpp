#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; cin >> n;
    vector<vector<int>> adj(n + 1);
    for (int i = 1; i < n; i++) {
        int a, b; cin >> a >> b;
        adj[a].push_back(b);
        adj[b].push_back(a);
    }
    vector<int> order = {1}, parent(n + 1, 0);
    for (int i = 0; i < (int)order.size(); i++) {
        int u = order[i];
        for (int v : adj[u])
            if (v != parent[u]) { parent[v] = u; order.push_back(v); }
    }
    vector<char> used(n + 1, 0);
    int ans = 0;
    for (int i = n - 1; i > 0; i--) {
        int u = order[i], p = parent[u];
        if (!used[u] && !used[p]) { used[u] = used[p] = 1; ans++; }
    }
    cout << ans << "\n";
}

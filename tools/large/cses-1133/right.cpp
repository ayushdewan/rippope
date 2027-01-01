#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    vector<vector<int>> adj(n + 1);
    for (int i = 0; i < n - 1; i++) {
        int a, b;
        cin >> a >> b;
        adj[a].push_back(b);
        adj[b].push_back(a);
    }
    vector<int> parent(n + 1, 0), depth(n + 1, 0), ord;
    ord.reserve(n);
    ord.push_back(1);
    for (int i = 0; i < n; i++) {
        int u = ord[i];
        for (int v : adj[u]) {
            if (v != parent[u]) {
                parent[v] = u;
                depth[v] = depth[u] + 1;
                ord.push_back(v);
            }
        }
    }
    vector<long long> sub(n + 1, 1);
    long long root_sum = 0;
    for (int i = n - 1; i >= 0; i--) {
        int u = ord[i];
        root_sum += depth[u];
        if (parent[u] != 0) sub[parent[u]] += sub[u];
    }
    vector<long long> ans(n + 1, 0);
    ans[1] = root_sum;
    for (int i = 1; i < n; i++) {
        int u = ord[i];
        ans[u] = ans[parent[u]] + (n - 2 * sub[u]);
    }
    for (int i = 1; i <= n; i++) {
        if (i > 1) cout << ' ';
        cout << ans[i];
    }
    cout << '\n';
    return 0;
}

#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    cin >> n >> q;
    vector<vector<int>> adj(n + 1);
    for (int i = 0; i < n - 1; ++i) {
        int a, b;
        cin >> a >> b;
        adj[a].push_back(b);
        adj[b].push_back(a);
    }
    vector<int> parent(n + 1, 0), depth(n + 1, 0), order{1};
    for (int i = 0; i < n; ++i) {
        int u = order[i];
        for (int v : adj[u])
            if (v != parent[u]) {
                parent[v] = u;
                depth[v] = depth[u] + 1;
                order.push_back(v);
            }
    }
    while (q--) {
        int a, b, d = 0;
        cin >> a >> b;
        while (a != b) {
            if (depth[a] < depth[b]) swap(a, b);
            a = parent[a];
            ++d;
        }
        cout << d << "\n";
    }
}

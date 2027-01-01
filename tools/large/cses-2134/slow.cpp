#include <bits/stdc++.h>
using namespace std;

// Independent witness: naive parent-pointer LCA walk for every path query.
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n, q;
    if (!(cin >> n >> q)) return 0;
    vector<int> val(n + 1);
    for (int i = 1; i <= n; ++i) cin >> val[i];

    vector<vector<int>> adj(n + 1);
    for (int i = 0; i < n - 1; ++i) {
        int a, b;
        cin >> a >> b;
        adj[a].push_back(b);
        adj[b].push_back(a);
    }

    vector<int> par(n + 1, 0), dep(n + 1, 0);
    queue<int> bfs;
    bfs.push(1);
    while (!bfs.empty()) {
        int u = bfs.front();
        bfs.pop();
        for (int v : adj[u]) {
            if (v == par[u]) continue;
            par[v] = u;
            dep[v] = dep[u] + 1;
            bfs.push(v);
        }
    }

    bool first = true;
    for (int i = 0; i < q; ++i) {
        int type;
        cin >> type;
        if (type == 1) {
            int s, x;
            cin >> s >> x;
            val[s] = x;
        } else {
            int a, b;
            cin >> a >> b;
            int res = 0;
            while (dep[a] > dep[b]) {
                res = max(res, val[a]);
                a = par[a];
            }
            while (dep[b] > dep[a]) {
                res = max(res, val[b]);
                b = par[b];
            }
            while (a != b) {
                res = max(res, val[a]);
                res = max(res, val[b]);
                a = par[a];
                b = par[b];
            }
            res = max(res, val[a]);
            if (!first) cout << ' ';
            first = false;
            cout << res;
        }
    }
    if (!first) cout << '\n';
    return 0;
}

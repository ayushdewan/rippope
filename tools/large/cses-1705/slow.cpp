#include <bits/stdc++.h>
using namespace std;

// Direct BFS per query avoiding city c (independent of Block-Cut Tree).
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m, q;
    if (!(cin >> n >> m >> q)) return 0;
    vector<vector<int>> adj(n + 1);
    for (int i = 0; i < m; ++i) {
        int u, v;
        cin >> u >> v;
        adj[u].push_back(v);
        adj[v].push_back(u);
    }
    vector<int> vis(n + 1, 0);
    int stamp = 0;
    queue<int> qu;
    while (q--) {
        int a, b, c;
        cin >> a >> b >> c;
        if (a == c || b == c) {
            cout << "NO\n";
            continue;
        }
        if (a == b) {
            cout << "YES\n";
            continue;
        }
        ++stamp;
        while (!qu.empty()) qu.pop();
        vis[a] = stamp;
        qu.push(a);
        bool found = false;
        while (!qu.empty()) {
            int u = qu.front();
            qu.pop();
            if (u == b) { found = true; break; }
            for (int v : adj[u]) {
                if (v != c && vis[v] != stamp) {
                    vis[v] = stamp;
                    qu.push(v);
                }
            }
        }
        cout << (found ? "YES\n" : "NO\n");
    }
    return 0;
}

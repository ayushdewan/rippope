#include <bits/stdc++.h>
using namespace std;

// Direct BFS from a for each query (a, b).
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n, m, q;
    cin >> n >> m >> q;
    vector<vector<int>> adj(n + 1);
    for (int i = 0; i < m; ++i) {
        int a, b;
        cin >> a >> b;
        adj[a].push_back(b);
    }

    vector<int> vis(n + 1, 0);
    queue<int> qu;
    for (int qi = 1; qi <= q; ++qi) {
        int a, b;
        cin >> a >> b;
        if (a == b) {
            cout << "YES\n";
            continue;
        }
        while (!qu.empty()) qu.pop();
        vis[a] = qi;
        qu.push(a);
        bool ok = false;
        while (!qu.empty()) {
            int u = qu.front();
            qu.pop();
            for (int v : adj[u]) {
                if (v == b) { ok = true; break; }
                if (vis[v] != qi) {
                    vis[v] = qi;
                    qu.push(v);
                }
            }
            if (ok) break;
        }
        cout << (ok ? "YES\n" : "NO\n");
    }
    return 0;
}

#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m;
    if (!(cin >> n >> m)) return 0;
    vector<vector<int>> adj(n + 1);
    for (int i = 0; i < m; ++i) {
        int a, b;
        cin >> a >> b;
        adj[a].push_back(b);
    }
    vector<int> vis(n + 1, 0);
    queue<int> q;
    for (int s = 1; s <= n; ++s) {
        q.push(s);
        vis[s] = s;
        while (!q.empty()) {
            int u = q.front();
            q.pop();
            for (int v : adj[u]) {
                if (vis[v] != s) {
                    vis[v] = s;
                    q.push(v);
                }
            }
        }
        for (int t = 1; t <= n; ++t) {
            if (vis[t] != s) {
                cout << "NO\n" << s << ' ' << t << '\n';
                return 0;
            }
        }
    }
    cout << "YES\n";
    return 0;
}

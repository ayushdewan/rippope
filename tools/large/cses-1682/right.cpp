#include <bits/stdc++.h>
using namespace std;

vector<char> bfs(int n, const vector<vector<int>>& adj, int start) {
    vector<char> vis(n + 1, 0);
    queue<int> q;
    vis[start] = 1;
    q.push(start);
    while (!q.empty()) {
        int u = q.front();
        q.pop();
        for (int v : adj[u]) {
            if (!vis[v]) {
                vis[v] = 1;
                q.push(v);
            }
        }
    }
    return vis;
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m;
    if (!(cin >> n >> m)) return 0;
    vector<vector<int>> adj(n + 1), radj(n + 1);
    for (int i = 0; i < m; ++i) {
        int a, b;
        cin >> a >> b;
        adj[a].push_back(b);
        radj[b].push_back(a);
    }
    auto v1 = bfs(n, adj, 1);
    for (int i = 1; i <= n; ++i) {
        if (!v1[i]) {
            cout << "NO\n1 " << i << '\n';
            return 0;
        }
    }
    auto v2 = bfs(n, radj, 1);
    for (int i = 1; i <= n; ++i) {
        if (!v2[i]) {
            cout << "NO\n" << i << " 1\n";
            return 0;
        }
    }
    cout << "YES\n";
    return 0;
}

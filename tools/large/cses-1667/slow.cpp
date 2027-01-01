#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m;
    if (!(cin >> n >> m)) return 0;
    vector<pair<int, int>> edges(m);
    vector<vector<int>> adj(n + 1);
    for (int i = 0; i < m; ++i) {
        int a, b;
        cin >> a >> b;
        edges[i] = {a, b};
        adj[a].push_back(b);
        adj[b].push_back(a);
    }
    const int INF = 1e9;
    vector<int> dist(n + 1, INF);
    dist[n] = 1;
    for (int iter = 0; iter < n - 1; ++iter) {
        bool changed = false;
        for (auto [a, b] : edges) {
            if (dist[b] + 1 < dist[a]) {
                dist[a] = dist[b] + 1;
                changed = true;
            }
            if (dist[a] + 1 < dist[b]) {
                dist[b] = dist[a] + 1;
                changed = true;
            }
        }
        if (!changed) break;
    }
    if (dist[1] >= INF) {
        cout << "IMPOSSIBLE\n";
        return 0;
    }
    vector<int> path = {1};
    int cur = 1;
    while (cur != n) {
        for (int nxt : adj[cur]) {
            if (dist[nxt] == dist[cur] - 1) {
                cur = nxt;
                path.push_back(cur);
                break;
            }
        }
    }
    cout << path.size() << '\n';
    for (size_t i = 0; i < path.size(); ++i) {
        if (i) cout << ' ';
        cout << path[i];
    }
    cout << '\n';
    return 0;
}

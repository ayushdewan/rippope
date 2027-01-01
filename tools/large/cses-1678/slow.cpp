#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m;
    if (!(cin >> n >> m)) return 0;
    vector<vector<int>> g(n + 1);
    for (int i = 0; i < m; ++i) {
        int a, b;
        cin >> a >> b;
        if (a != b) g[a].push_back(b);
    }

    vector<int> dist(n + 1), par(n + 1);
    queue<int> q;
    for (int s = 1; s <= n; ++s) {
        fill(dist.begin(), dist.end(), -1);
        fill(par.begin(), par.end(), -1);
        while (!q.empty()) q.pop();
        for (int v : g[s]) {
            if (dist[v] == -1) {
                dist[v] = 1;
                par[v] = s;
                q.push(v);
            }
        }
        while (!q.empty()) {
            int u = q.front();
            q.pop();
            for (int v : g[u]) {
                if (v == s) {
                    vector<int> cyc;
                    cyc.push_back(s);
                    int cur = u;
                    while (cur != s) {
                        cyc.push_back(cur);
                        cur = par[cur];
                    }
                    cyc.push_back(s);
                    reverse(cyc.begin(), cyc.end());
                    cout << cyc.size() << '\n';
                    for (int i = 0; i < (int)cyc.size(); ++i) {
                        if (i) cout << ' ';
                        cout << cyc[i];
                    }
                    cout << '\n';
                    return 0;
                }
                if (dist[v] == -1) {
                    dist[v] = dist[u] + 1;
                    par[v] = u;
                    q.push(v);
                }
            }
        }
    }

    cout << "IMPOSSIBLE\n";
    return 0;
}

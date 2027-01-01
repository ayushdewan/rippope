#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m, k;
    if (!(cin >> n >> m >> k)) return 0;
    vector<int> shops(k);
    for (int i = 0; i < k; ++i) cin >> shops[i];
    vector<vector<int>> adj(n + 1);
    for (int i = 0; i < m; ++i) {
        int a, b;
        cin >> a >> b;
        adj[a].push_back(b);
        adj[b].push_back(a);
    }

    vector<int> d1(n + 1, -1), s1(n + 1, 0);
    vector<int> d2(n + 1, -1), s2(n + 1, 0);
    queue<tuple<int, int, int>> q;
    for (int s : shops) {
        d1[s] = 0;
        s1[s] = s;
        q.push({s, s, 0});
    }

    while (!q.empty()) {
        auto [u, src, dist] = q.front();
        q.pop();
        int nd = dist + 1;
        for (int v : adj[u]) {
            if (s1[v] == 0) {
                s1[v] = src;
                d1[v] = nd;
                q.push({v, src, nd});
            } else if (s2[v] == 0 && s1[v] != src) {
                s2[v] = src;
                d2[v] = nd;
                q.push({v, src, nd});
            }
        }
    }

    for (int i = 1; i <= n; ++i) {
        int ans = -1;
        if (s1[i] != 0 && s1[i] != i) ans = d1[i];
        else if (s2[i] != 0) ans = d2[i];
        if (i > 1) cout << ' ';
        cout << ans;
    }
    cout << '\n';
    return 0;
}

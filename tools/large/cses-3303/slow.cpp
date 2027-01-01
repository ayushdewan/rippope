#include <bits/stdc++.h>
using namespace std;

// The better of the two plain ways: one search from all shops at once answers every city without a shop,
// and only the shops themselves get a search of their own, which stops at the first other shop.
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m, k;
    cin >> n >> m >> k;
    vector<int> shops(k);
    for (int& s : shops) cin >> s;
    vector<vector<int>> adj(n + 1);
    for (int i = 0; i < m; ++i) {
        int a, b;
        cin >> a >> b;
        adj[a].push_back(b);
        adj[b].push_back(a);
    }
    vector<char> shop(n + 1, 0);
    vector<int> ans(n + 1, -1), dist(n + 1, -1), order;
    for (int s : shops) shop[s] = 1, dist[s] = 0, order.push_back(s);
    for (size_t h = 0; h < order.size(); ++h) {
        int u = order[h];
        for (int v : adj[u])
            if (dist[v] < 0) dist[v] = dist[u] + 1, order.push_back(v);
    }
    for (int i = 1; i <= n; ++i)
        if (!shop[i]) ans[i] = dist[i];
    vector<int> seen(n + 1, 0);
    for (int s : shops) {
        seen[s] = s;
        dist[s] = 0;
        order.assign(1, s);
        for (size_t h = 0; h < order.size() && ans[s] < 0; ++h) {
            int u = order[h];
            for (int v : adj[u]) {
                if (seen[v] == s) continue;
                seen[v] = s;
                dist[v] = dist[u] + 1;
                if (shop[v]) {
                    ans[s] = dist[v];
                    break;
                }
                order.push_back(v);
            }
        }
    }
    for (int i = 1; i <= n; ++i) cout << ans[i] << ' ';
    cout << '\n';
}

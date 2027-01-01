// Keeps the useful roads as a forest and walks the path between the two cities for every query.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, m, q;
    cin >> n >> m >> q;
    vector<int> comp(n + 1), head(n + 1, 0), nxt(1, 0), to(1, 0), day(1, 0);
    iota(comp.begin(), comp.end(), 0);
    auto find = [&](int x) { while (comp[x] != x) x = comp[x] = comp[comp[x]]; return x; };
    for (int d = 1; d <= m; d++) {
        int a, b;
        cin >> a >> b;
        int x = find(a), y = find(b);
        if (x == y) continue;
        comp[x] = y;
        for (int k = 0; k < 2; k++) {
            to.push_back(b); day.push_back(d); nxt.push_back(head[a]); head[a] = to.size() - 1;
            swap(a, b);
        }
    }
    vector<int> par(n + 1, 0), up(n + 1, 0), depth(n + 1, -1), order;
    for (int r = 1; r <= n; r++) {
        if (depth[r] >= 0) continue;
        depth[r] = 0;
        order.assign(1, r);
        for (size_t i = 0; i < order.size(); i++) {
            int v = order[i];
            for (int e = head[v]; e; e = nxt[e]) {
                int u = to[e];
                if (depth[u] >= 0) continue;
                depth[u] = depth[v] + 1; par[u] = v; up[u] = day[e];
                order.push_back(u);
            }
        }
    }
    while (q--) {
        int a, b;
        cin >> a >> b;
        if (find(a) != find(b)) { cout << -1 << "\n"; continue; }
        int ans = 0;
        while (a != b) {
            if (depth[a] < depth[b]) swap(a, b);
            ans = max(ans, up[a]);
            a = par[a];
        }
        cout << ans << "\n";
    }
}

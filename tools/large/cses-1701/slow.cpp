#include <bits/stdc++.h>
using namespace std;
// The shape of the first tree hung from node 1, then every node of the second tree as its root until one matches.
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int t; cin >> t;
    while (t--) {
        int n; cin >> n;
        vector<vector<int>> g(n + 1), h(n + 1);
        for (auto* a : {&g, &h})
            for (int i = 1; i < n; i++) {
                int x, y; cin >> x >> y;
                (*a)[x].push_back(y);
                (*a)[y].push_back(x);
            }
        map<vector<int>, int> ids;
        vector<int> par(n + 1), order, id(n + 1), ch;
        auto shape = [&](const vector<vector<int>>& a, int root) {
            order.assign(1, root); par[root] = 0;
            for (size_t i = 0; i < order.size(); i++)
                for (int v : a[order[i]])
                    if (v != par[order[i]]) { par[v] = order[i]; order.push_back(v); }
            for (int i = n - 1; i >= 0; i--) {
                int u = order[i];
                ch.clear();
                for (int v : a[u]) if (v != par[u]) ch.push_back(id[v]);
                sort(ch.begin(), ch.end());
                id[u] = ids.emplace(ch, (int)ids.size() + 1).first->second;
            }
            return id[root];
        };
        int want = shape(g, 1);
        bool found = false;
        for (int r = 1; r <= n && !found; r++)
            if (h[r].size() == g[1].size()) found = shape(h, r) == want;
        cout << (found ? "YES\n" : "NO\n");
    }
}

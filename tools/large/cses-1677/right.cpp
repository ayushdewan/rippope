#include <bits/stdc++.h>
using namespace std;

struct DSU {
    vector<int> p, sz;
    int comps;
    DSU(int n) : p(n + 1), sz(n + 1, 1), comps(n) {
        iota(p.begin(), p.end(), 0);
    }
    int find(int x) {
        while (p[x] != x) {
            p[x] = p[p[x]];
            x = p[x];
        }
        return x;
    }
    void unite(int a, int b) {
        a = find(a);
        b = find(b);
        if (a == b) return;
        if (sz[a] < sz[b]) swap(a, b);
        p[b] = a;
        sz[a] += sz[b];
        comps--;
    }
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m, k;
    if (!(cin >> n >> m >> k)) return 0;
    vector<pair<int, int>> edges(m);
    for (int i = 0; i < m; ++i) {
        int a, b;
        cin >> a >> b;
        if (a > b) swap(a, b);
        edges[i] = {a, b};
    }
    vector<pair<int, int>> breaks(k);
    for (int i = 0; i < k; ++i) {
        int a, b;
        cin >> a >> b;
        if (a > b) swap(a, b);
        breaks[i] = {a, b};
    }
    vector<pair<int, int>> sorted_breaks = breaks;
    sort(sorted_breaks.begin(), sorted_breaks.end());

    DSU dsu(n);
    for (const auto& e : edges) {
        if (!binary_search(sorted_breaks.begin(), sorted_breaks.end(), e)) {
            dsu.unite(e.first, e.second);
        }
    }
    vector<int> ans(k);
    for (int i = k - 1; i >= 0; --i) {
        ans[i] = dsu.comps;
        dsu.unite(breaks[i].first, breaks[i].second);
    }
    for (int i = 0; i < k; ++i) {
        if (i) cout << ' ';
        cout << ans[i];
    }
    cout << '\n';
    return 0;
}

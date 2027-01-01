#include <bits/stdc++.h>
using namespace std;
int n, m, q;
int par[100005];
int find(int x) {
    while (par[x] != x) x = par[x] = par[par[x]];
    return x;
}
bool unite(int a, int b) {
    a = find(a); b = find(b);
    if (a == b) return false;
    par[a] = b;
    return true;
}
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    cin >> n >> m >> q;
    vector<int> a(m), b(m), w(m), order(m);
    for (int i = 0; i < m; i++) cin >> a[i] >> b[i] >> w[i];
    iota(order.begin(), order.end(), 0);
    stable_sort(order.begin(), order.end(), [&](int x, int y) { return w[x] < w[y]; });
    // only the edges of one lightest tree are needed to know what is connected below a weight
    vector<array<int, 3>> tree;
    for (int i = 1; i <= n; i++) par[i] = i;
    for (int i : order)
        if (unite(a[i], b[i])) tree.push_back({w[i], a[i], b[i]});
    while (q--) {
        int k; cin >> k;
        vector<pair<int, int>> set(k);
        for (auto& e : set) { cin >> e.second; e.second--; e.first = w[e.second]; }
        sort(set.begin(), set.end());
        bool ok = true;
        size_t at = 0;
        for (int i = 1; i <= n; i++) par[i] = i;
        for (int i = 0; i < k && ok;) {
            int weight = set[i].first;
            while (at < tree.size() && tree[at][0] < weight) unite(tree[at][1], tree[at][2]), at++;
            for (; i < k && set[i].first == weight; i++)
                if (!unite(a[set[i].second], b[set[i].second])) ok = false;
            if (i < k) {  // take the set's own edges out again by starting from nothing
                for (int v = 1; v <= n; v++) par[v] = v;
                at = 0;
            }
        }
        cout << (ok ? "YES" : "NO") << "\n";
    }
}

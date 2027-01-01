#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    cin >> n >> q;
    if (n <= 0) return 0;
    vector<int> val(n + 1);
    for (int i = 1; i <= n; ++i) cin >> val[i];

    vector<vector<int>> adj(n + 1);
    for (int i = 0; i < n - 1; ++i) {
        int a, b;
        cin >> a >> b;
        adj[a].push_back(b);
        adj[b].push_back(a);
    }

    // Iterative BFS/order for parent, depth, subtree size, heavy child
    vector<int> par(n + 1, 0), dep(n + 1, 0), order;
    order.reserve(n);
    order.push_back(1);
    for (int i = 0; i < n; ++i) {
        int u = order[i];
        for (int v : adj[u]) {
            if (v == par[u]) continue;
            par[v] = u;
            dep[v] = dep[u] + 1;
            order.push_back(v);
        }
    }

    vector<int> sz(n + 1, 1), heavy(n + 1, 0);
    for (int i = n - 1; i >= 0; --i) {
        int u = order[i];
        int best = 0;
        for (int v : adj[u]) {
            if (v == par[u]) continue;
            sz[u] += sz[v];
            if (sz[v] > best) {
                best = sz[v];
                heavy[u] = v;
            }
        }
    }

    // Iterative HLD decomposition
    vector<int> head(n + 1, 0), pos(n + 1, 0);
    int cur_pos = 0;
    vector<pair<int, int>> st;
    st.reserve(n);
    st.push_back({1, 1});
    while (!st.empty()) {
        auto [u, h] = st.back();
        st.pop_back();
        while (u) {
            head[u] = h;
            pos[u] = cur_pos++;
            for (int v : adj[u]) {
                if (v == par[u] || v == heavy[u]) continue;
                st.push_back({v, v});
            }
            u = heavy[u];
        }
    }

    // Iterative segment tree for range maximum
    int N = 1;
    while (N < n) N <<= 1;
    vector<int> seg(2 * N, 0);
    for (int u = 1; u <= n; ++u) seg[N + pos[u]] = val[u];
    for (int i = N - 1; i >= 1; --i) seg[i] = max(seg[2 * i], seg[2 * i + 1]);

    auto update = [&](int idx, int x) {
        int p = idx + N;
        seg[p] = x;
        for (p >>= 1; p >= 1; p >>= 1) seg[p] = max(seg[2 * p], seg[2 * p + 1]);
    };

    auto range_max = [&](int l, int r) {
        int res = 0;
        for (l += N, r += N; l <= r; l >>= 1, r >>= 1) {
            if (l & 1) res = max(res, seg[l++]);
            if (!(r & 1)) res = max(res, seg[r--]);
        }
        return res;
    };

    auto path_max = [&](int a, int b) {
        int res = 0;
        while (head[a] != head[b]) {
            if (dep[head[a]] < dep[head[b]]) swap(a, b);
            res = max(res, range_max(pos[head[a]], pos[a]));
            a = par[head[a]];
        }
        if (dep[a] > dep[b]) swap(a, b);
        res = max(res, range_max(pos[a], pos[b]));
        return res;
    };

    bool first = true;
    for (int i = 0; i < q; ++i) {
        int type;
        cin >> type;
        if (type == 1) {
            int s, x;
            cin >> s >> x;
            update(pos[s], x);
        } else {
            int a, b;
            cin >> a >> b;
            if (!first) cout << ' ';
            first = false;
            cout << path_max(a, b);
        }
    }
    if (!first) cout << '\n';
    return 0;
}

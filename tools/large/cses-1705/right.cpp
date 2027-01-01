#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m, q;
    if (!(cin >> n >> m >> q)) return 0;

    vector<vector<int>> adj(n + 1);
    for (int i = 0; i < m; ++i) {
        int u, v;
        cin >> u >> v;
        if (u == v) continue;
        adj[u].push_back(v);
        adj[v].push_back(u);
    }

    if (n == 1) {
        while (q--) {
            int a, b, c;
            cin >> a >> b >> c;
            cout << ((a == c || b == c) ? "NO\n" : "YES\n");
        }
        return 0;
    }

    // Build Block-Cut Tree (round nodes 1..n, square nodes n+1..tot) iteratively
    vector<int> tin(n + 1, 0), low(n + 1, 0), st;
    int timer = 0, tot = n;
    vector<vector<int>> tree(2 * n + 2);

    struct Frame {
        int u;
        int idx;
    };
    vector<Frame> call_st;
    call_st.reserve(n + 1);
    tin[1] = low[1] = ++timer;
    st.push_back(1);
    call_st.push_back({1, 0});
    while (!call_st.empty()) {
        int u = call_st.back().u;
        int& idx = call_st.back().idx;
        if (idx < (int)adj[u].size()) {
            int v = adj[u][idx++];
            if (!tin[v]) {
                tin[v] = low[v] = ++timer;
                st.push_back(v);
                call_st.push_back({v, 0});
            } else {
                low[u] = min(low[u], tin[v]);
            }
        } else {
            call_st.pop_back();
            if (!call_st.empty()) {
                int p = call_st.back().u;
                low[p] = min(low[p], low[u]);
                if (low[u] >= tin[p]) {
                    int sq = ++tot;
                    if (sq >= (int)tree.size()) tree.resize(sq + 1);
                    tree[sq].push_back(p);
                    tree[p].push_back(sq);
                    while (true) {
                        int x = st.back();
                        st.pop_back();
                        tree[sq].push_back(x);
                        tree[x].push_back(sq);
                        if (x == u) break;
                    }
                }
            }
        }
    }

    // Root the Block-Cut Tree at 1 and build LCA binary lifting + Euler tour
    int LOG = 1;
    while ((1 << LOG) <= tot) ++LOG;
    vector<vector<int>> up(LOG, vector<int>(tot + 1, 1));
    vector<int> depth(tot + 1, 0), in_t(tot + 1, 0), out_t(tot + 1, 0);
    int et = 0;

    // Iterative DFS on Block-Cut Tree to avoid stack overflow on chains of 200k nodes
    vector<tuple<int, int, int>> dfs_st;
    dfs_st.reserve(tot + 1);
    dfs_st.push_back({1, 1, 0});
    while (!dfs_st.empty()) {
        auto& [u, p, idx] = dfs_st.back();
        if (idx == 0) {
            in_t[u] = ++et;
            up[0][u] = p;
        }
        if (idx < (int)tree[u].size()) {
            int v = tree[u][idx++];
            if (v == p) continue;
            depth[v] = depth[u] + 1;
            dfs_st.push_back({v, u, 0});
        } else {
            out_t[u] = et;
            dfs_st.pop_back();
        }
    }

    for (int k = 1; k < LOG; ++k) {
        for (int u = 1; u <= tot; ++u) {
            up[k][u] = up[k - 1][up[k - 1][u]];
        }
    }

    auto is_anc = [&](int u, int v) {
        return in_t[u] <= in_t[v] && out_t[v] <= out_t[u];
    };

    auto lca = [&](int u, int v) {
        if (is_anc(u, v)) return u;
        if (is_anc(v, u)) return v;
        for (int k = LOG - 1; k >= 0; --k) {
            if (!is_anc(up[k][u], v)) u = up[k][u];
        }
        return up[0][u];
    };

    while (q--) {
        int a, b, c;
        cin >> a >> b >> c;
        if (a == c || b == c) {
            cout << "NO\n";
        } else if (a == b) {
            cout << "YES\n";
        } else {
            int L = lca(a, b);
            bool blocked = is_anc(L, c) && (is_anc(c, a) || is_anc(c, b));
            cout << (blocked ? "NO\n" : "YES\n");
        }
    }
    return 0;
}

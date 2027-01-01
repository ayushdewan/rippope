#include <algorithm>
#include <iostream>
#include <utility>
#include <vector>

using namespace std;

static constexpr int INF = 1e9;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n, q;
    if (!(cin >> n >> q)) return 0;

    vector<int> dist_coin(n + 1, INF);
    vector<int> bfs_q;
    bfs_q.reserve(n);
    for (int i = 1; i <= n; ++i) {
        int c;
        cin >> c;
        if (c) {
            dist_coin[i] = 0;
            bfs_q.push_back(i);
        }
    }

    vector<int> ea(n), eb(n), deg(n + 1, 0);
    for (int i = 0; i < n - 1; ++i) {
        cin >> ea[i] >> eb[i];
        deg[ea[i]]++;
        deg[eb[i]]++;
    }

    vector<int> start(n + 2, 0);
    for (int i = 1; i <= n; ++i) start[i + 1] = start[i] + deg[i];
    vector<int> adj(2 * (n - 1));
    vector<int> cur(start.begin(), start.end());
    for (int i = 0; i < n - 1; ++i) {
        adj[cur[ea[i]]++] = eb[i];
        adj[cur[eb[i]]++] = ea[i];
    }

    // Multi-source BFS for distance to nearest coin
    for (int i = 0; i < static_cast<int>(bfs_q.size()); ++i) {
        int u = bfs_q[i];
        int nd = dist_coin[u] + 1;
        for (int e = start[u]; e < start[u + 1]; ++e) {
            int v = adj[e];
            if (dist_coin[v] > nd) {
                dist_coin[v] = nd;
                bfs_q.push_back(v);
            }
        }
    }

    // Iterative BFS to establish parent, depth, and order
    vector<int> parent(n + 1, 0), depth(n + 1, 0), order;
    order.reserve(n);
    order.push_back(1);
    for (int i = 0; i < n; ++i) {
        int u = order[i];
        for (int e = start[u]; e < start[u + 1]; ++e) {
            int v = adj[e];
            if (v != parent[u]) {
                parent[v] = u;
                depth[v] = depth[u] + 1;
                order.push_back(v);
            }
        }
    }

    // Subtree sizes and heavy child
    vector<int> sub(n + 1, 1), heavy(n + 1, 0);
    for (int i = n - 1; i >= 1; --i) {
        int u = order[i];
        int p = parent[u];
        sub[p] += sub[u];
        if (sub[u] > sub[heavy[p]]) heavy[p] = u;
    }

    // Iterative HLD decomposition
    vector<int> head(n + 1, 0), pos(n + 1, 0);
    vector<pair<int, int>> st;
    st.reserve(n);
    st.push_back({1, 1});
    int timer = 0;
    while (!st.empty()) {
        auto [u, h] = st.back();
        st.pop_back();
        head[u] = h;
        pos[u] = timer++;
        for (int e = start[u]; e < start[u + 1]; ++e) {
            int v = adj[e];
            if (v != parent[u] && v != heavy[u]) st.push_back({v, v});
        }
        if (heavy[u]) st.push_back({heavy[u], h});
    }

    // Iterative bottom-up RMQ segment tree over HLD positions
    vector<int> seg(2 * n, INF);
    for (int u = 1; u <= n; ++u) seg[n + pos[u]] = dist_coin[u];
    for (int i = n - 1; i >= 1; --i) seg[i] = min(seg[i << 1], seg[i << 1 | 1]);

    auto query_seg = [&](int l, int r) {
        int res = INF;
        for (l += n, r += n + 1; l < r; l >>= 1, r >>= 1) {
            if (l & 1) res = min(res, seg[l++]);
            if (r & 1) res = min(res, seg[--r]);
        }
        return res;
    };

    while (q--) {
        int a, b;
        cin >> a >> b;
        int oa = a, ob = b;
        int best = INF;
        while (head[a] != head[b]) {
            if (depth[head[a]] < depth[head[b]]) swap(a, b);
            best = min(best, query_seg(pos[head[a]], pos[a]));
            a = parent[head[a]];
        }
        if (depth[a] > depth[b]) swap(a, b);
        best = min(best, query_seg(pos[a], pos[b]));
        int lca = a;
        int path_len = depth[oa] + depth[ob] - 2 * depth[lca];
        cout << path_len + 2 * best << '\n';
    }
    return 0;
}

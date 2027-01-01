#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    vector<int> c(n + 1);
    for (int i = 1; i <= n; ++i) cin >> c[i];
    vector<vector<int>> adj(n + 1);
    for (int i = 0; i < n - 1; ++i) {
        int a, b;
        cin >> a >> b;
        adj[a].push_back(b);
        adj[b].push_back(a);
    }

    // Coordinate compress colors
    vector<int> vals(c.begin() + 1, c.end());
    sort(vals.begin(), vals.end());
    vals.erase(unique(vals.begin(), vals.end()), vals.end());
    for (int i = 1; i <= n; ++i) {
        c[i] = int(lower_bound(vals.begin(), vals.end(), c[i]) - vals.begin());
    }

    // Iterative Euler tour
    vector<int> tin(n + 1), tout(n + 1), order(n + 1), parent(n + 1, 0), it(n + 1, 0);
    int timer = 0;
    vector<int> st;
    st.push_back(1);
    while (!st.empty()) {
        int u = st.back();
        if (it[u] == 0) {
            tin[u] = ++timer;
            order[timer] = u;
        }
        if (it[u] < (int)adj[u].size()) {
            int v = adj[u][it[u]++];
            if (v == parent[u]) continue;
            parent[v] = u;
            st.push_back(v);
        } else {
            tout[u] = timer;
            st.pop_back();
        }
    }

    // Offline distinct elements on [tin[u], tout[u]]
    vector<vector<int>> by_r(n + 1);
    for (int u = 1; u <= n; ++u) by_r[tout[u]].push_back(u);

    vector<int> bit(n + 1, 0);
    auto add = [&](int i, int delta) {
        for (; i <= n; i += i & -i) bit[i] += delta;
    };
    auto sum = [&](int i) {
        int s = 0;
        for (; i > 0; i -= i & -i) s += bit[i];
        return s;
    };

    vector<int> last(vals.size(), 0), ans(n + 1, 0);
    for (int r = 1; r <= n; ++r) {
        int col = c[order[r]];
        if (last[col]) add(last[col], -1);
        last[col] = r;
        add(r, 1);
        int pref_r = sum(r);
        for (int u : by_r[r]) {
            ans[u] = pref_r - sum(tin[u] - 1);
        }
    }

    for (int i = 1; i <= n; ++i) {
        if (i > 1) cout << ' ';
        cout << ans[i];
    }
    cout << '\n';
    return 0;
}

#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n, m;
    cin >> n >> m;
    vector<vector<int>> adj(n + 1);
    for (int i = 0; i < m; ++i) {
        int a, b;
        cin >> a >> b;
        adj[a].push_back(b);
        adj[b].push_back(a);
    }

    vector<int> tin(n + 1, 0), low(n + 1, 0), child_cnt(n + 1, 0);
    vector<char> is_art(n + 1, 0);
    int timer = 0;

    struct Frame {
        int u, p, idx;
    };
    vector<Frame> st;
    st.reserve(n);
    tin[1] = low[1] = ++timer;
    st.push_back({1, 0, 0});

    while (!st.empty()) {
        Frame& cur = st.back();
        int u = cur.u, p = cur.p;
        if (cur.idx < (int)adj[u].size()) {
            int v = adj[u][cur.idx++];
            if (v == p) continue;
            if (tin[v] != 0) {
                if (tin[v] < low[u]) low[u] = tin[v];
            } else {
                ++child_cnt[u];
                tin[v] = low[v] = ++timer;
                st.push_back({v, u, 0});
            }
        } else {
            st.pop_back();
            if (p != 0) {
                if (low[u] < low[p]) low[p] = low[u];
                if (p != 1 && low[u] >= tin[p]) is_art[p] = 1;
            } else {
                if (child_cnt[u] >= 2) is_art[u] = 1;
            }
        }
    }

    vector<int> ans;
    for (int i = 1; i <= n; ++i) {
        if (is_art[i]) ans.push_back(i);
    }
    cout << ans.size() << '\n';
    for (int i = 0; i < (int)ans.size(); ++i) {
        if (i > 0) cout << ' ';
        cout << ans[i];
    }
    if (!ans.empty()) cout << '\n';
    return 0;
}

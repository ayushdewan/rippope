#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    if (!(cin >> n >> q)) return 0;
    vector<int> t(n + 1), indeg(n + 1, 0);
    for (int i = 1; i <= n; i++) {
        cin >> t[i];
        indeg[t[i]]++;
    }
    queue<int> que;
    for (int i = 1; i <= n; i++) {
        if (indeg[i] == 0) que.push(i);
    }
    vector<char> on_cycle(n + 1, 1);
    while (!que.empty()) {
        int u = que.front();
        que.pop();
        on_cycle[u] = 0;
        if (--indeg[t[u]] == 0) que.push(t[u]);
    }

    vector<int> comp(n + 1, -1), cyc_pos(n + 1, 0), cyc_len;
    vector<int> root(n + 1, 0), depth(n + 1, 0), tin(n + 1, 0), tout(n + 1, 0);
    vector<vector<int>> rev(n + 1);
    for (int i = 1; i <= n; i++) {
        if (!on_cycle[i]) rev[t[i]].push_back(i);
    }

    for (int i = 1; i <= n; i++) {
        if (on_cycle[i] && comp[i] == -1) {
            int cid = (int)cyc_len.size();
            int cur = i, len = 0;
            while (comp[cur] == -1) {
                comp[cur] = cid;
                cyc_pos[cur] = len++;
                root[cur] = cur;
                cur = t[cur];
            }
            cyc_len.push_back(len);
        }
    }

    int timer = 0;
    vector<pair<int, int>> st;
    for (int i = 1; i <= n; i++) {
        if (!on_cycle[i]) continue;
        st.push_back({i, 0});
        while (!st.empty()) {
            auto& [u, idx] = st.back();
            if (idx == 0) tin[u] = ++timer;
            if (idx < (int)rev[u].size()) {
                int v = rev[u][idx++];
                comp[v] = comp[i];
                root[v] = i;
                depth[v] = depth[u] + 1;
                st.push_back({v, 0});
            } else {
                tout[u] = timer;
                st.pop_back();
            }
        }
    }

    while (q--) {
        int a, b;
        cin >> a >> b;
        if (comp[a] != comp[b]) {
            cout << -1 << '\n';
        } else if (depth[b] > 0) {
            if (root[a] == root[b] && tin[b] <= tin[a] && tout[a] <= tout[b]) {
                cout << (depth[a] - depth[b]) << '\n';
            } else {
                cout << -1 << '\n';
            }
        } else {
            int r = root[a];
            int len = cyc_len[comp[a]];
            int cd = (cyc_pos[b] - cyc_pos[r] + len) % len;
            cout << (depth[a] + cd) << '\n';
        }
    }
    return 0;
}

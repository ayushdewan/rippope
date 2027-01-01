#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n, m;
    if (!(cin >> n >> m)) return 0;
    vector<vector<int>> adj(n + 1), radj(n + 1);
    for (int i = 0; i < m; ++i) {
        int a, b;
        cin >> a >> b;
        adj[a].push_back(b);
        radj[b].push_back(a);
    }

    // Iterative Kosaraju's algorithm
    vector<char> vis(n + 1, 0);
    vector<int> order;
    order.reserve(n);

    for (int s = 1; s <= n; ++s) {
        if (vis[s]) continue;
        vector<pair<int, int>> st;
        st.push_back({s, 0});
        vis[s] = 1;
        while (!st.empty()) {
            auto& [u, idx] = st.back();
            if (idx < (int)adj[u].size()) {
                int v = adj[u][idx++];
                if (!vis[v]) {
                    vis[v] = 1;
                    st.push_back({v, 0});
                }
            } else {
                order.push_back(u);
                st.pop_back();
            }
        }
    }

    vector<int> comp(n + 1, 0);
    int k = 0;
    for (int i = n - 1; i >= 0; --i) {
        int s = order[i];
        if (comp[s]) continue;
        ++k;
        vector<int> st = {s};
        comp[s] = k;
        while (!st.empty()) {
            int u = st.back();
            st.pop_back();
            for (int v : radj[u]) {
                if (!comp[v]) {
                    comp[v] = k;
                    st.push_back(v);
                }
            }
        }
    }

    cout << k << '\n';
    for (int i = 1; i <= n; ++i) {
        if (i > 1) cout << ' ';
        cout << comp[i];
    }
    cout << '\n';
    return 0;
}

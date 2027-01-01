#include <algorithm>
#include <cstdint>
#include <iostream>
#include <utility>
#include <vector>

using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n, m;
    if (!(cin >> n >> m)) return 0;

    vector<long long> coins(n);
    for (int i = 0; i < n; ++i) cin >> coins[i];

    vector<vector<int>> adj(n), radj(n);
    for (int i = 0; i < m; ++i) {
        int a, b;
        cin >> a >> b;
        --a;
        --b;
        adj[a].push_back(b);
        radj[b].push_back(a);
    }

    // Iterative Kosaraju pass 1: finishing order
    vector<uint8_t> vis(n, 0);
    vector<int> order;
    order.reserve(n);
    vector<pair<int, int>> st;
    st.reserve(n);
    for (int start = 0; start < n; ++start) {
        if (vis[start]) continue;
        vis[start] = 1;
        st.emplace_back(start, 0);
        while (!st.empty()) {
            auto& [u, idx] = st.back();
            if (idx < (int)adj[u].size()) {
                int v = adj[u][idx++];
                if (!vis[v]) {
                    vis[v] = 1;
                    st.emplace_back(v, 0);
                }
            } else {
                order.push_back(u);
                st.pop_back();
            }
        }
    }

    // Iterative Kosaraju pass 2: assign SCC ids in topological order
    vector<int> comp(n, -1);
    vector<long long> comp_coins;
    vector<int> q;
    q.reserve(n);
    int num_comp = 0;
    for (int i = n - 1; i >= 0; --i) {
        int start = order[i];
        if (comp[start] != -1) continue;
        comp[start] = num_comp;
        long long total = 0;
        q.clear();
        q.push_back(start);
        for (size_t head = 0; head < q.size(); ++head) {
            int u = q[head];
            total += coins[u];
            for (int v : radj[u]) {
                if (comp[v] == -1) {
                    comp[v] = num_comp;
                    q.push_back(v);
                }
            }
        }
        comp_coins.push_back(total);
        ++num_comp;
    }

    // Longest path DP on condensation DAG (comp[u] < comp[v] for all cross-SCC edges u -> v)
    vector<vector<int>> dag(num_comp);
    for (int u = 0; u < n; ++u) {
        int cu = comp[u];
        for (int v : adj[u]) {
            int cv = comp[v];
            if (cu != cv) dag[cu].push_back(cv);
        }
    }

    vector<long long> dp = comp_coins;
    long long ans = 0;
    for (int c = 0; c < num_comp; ++c) {
        ans = max(ans, dp[c]);
        for (int nxt : dag[c]) {
            dp[nxt] = max(dp[nxt], dp[c] + comp_coins[nxt]);
        }
    }

    cout << ans << '\n';
    return 0;
}

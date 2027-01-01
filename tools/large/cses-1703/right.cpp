#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n, m;
    if (!(cin >> n >> m)) return 0;

    vector<vector<int>> adj(n + 1);
    for (int i = 0; i < m; i++) {
        int a, b;
        cin >> a >> b;
        adj[a].push_back(b);
    }

    // Iterative DFS from 1 to compute DFS order (1..T) and DFS tree parents
    vector<int> dfn(n + 1, 0), rev(n + 1, 0), par(n + 1, 0);
    vector<int> next_edge(n + 1, 0);
    int timer = 0;
    {
        vector<int> st;
        dfn[1] = ++timer;
        rev[timer] = 1;
        st.push_back(1);
        while (!st.empty()) {
            int u = st.back();
            if (next_edge[u] < (int)adj[u].size()) {
                int v = adj[u][next_edge[u]++];
                if (!dfn[v]) {
                    dfn[v] = ++timer;
                    rev[timer] = v;
                    par[dfn[v]] = dfn[u];
                    st.push_back(v);
                }
            } else {
                st.pop_back();
            }
        }
    }

    int T = timer;
    vector<vector<int>> radj(T + 1);
    for (int u = 1; u <= n; u++) {
        if (!dfn[u]) continue;
        int du = dfn[u];
        for (int v : adj[u]) {
            if (dfn[v]) {
                radj[dfn[v]].push_back(du);
            }
        }
    }

    // Lengauer-Tarjan dominator tree on 1..T
    vector<int> sdom(T + 1), dsu(T + 1), label(T + 1), idom(T + 1, 0);
    vector<vector<int>> bucket(T + 1);
    for (int i = 1; i <= T; i++) {
        sdom[i] = i;
        dsu[i] = i;
        label[i] = i;
    }

    vector<int> chain;
    auto eval = [&](int v) -> int {
        if (dsu[v] == v) return v;
        chain.clear();
        int x = v;
        while (dsu[dsu[x]] != dsu[x]) {
            chain.push_back(x);
            x = dsu[x];
        }
        int root = dsu[x];
        for (int idx = (int)chain.size() - 1; idx >= 0; idx--) {
            int u = chain[idx];
            int p = dsu[u];
            if (sdom[label[p]] < sdom[label[u]]) {
                label[u] = label[p];
            }
            dsu[u] = root;
        }
        return label[v];
    };

    for (int w = T; w >= 2; w--) {
        for (int u : radj[w]) {
            int z = eval(u);
            if (sdom[z] < sdom[w]) sdom[w] = sdom[z];
        }
        bucket[sdom[w]].push_back(w);
        int p = par[w];
        dsu[w] = p;
        for (int v : bucket[p]) {
            int u = eval(v);
            idom[v] = (sdom[u] < sdom[v]) ? u : p;
        }
        bucket[p].clear();
    }

    for (int w = 2; w <= T; w++) {
        if (idom[w] != sdom[w]) {
            idom[w] = idom[idom[w]];
        }
    }

    vector<int> ans;
    for (int cur = dfn[n]; cur != 0; cur = idom[cur]) {
        ans.push_back(rev[cur]);
        if (cur == 1) break;
    }
    sort(ans.begin(), ans.end());

    cout << ans.size() << '\n';
    for (int i = 0; i < (int)ans.size(); i++) {
        if (i) cout << ' ';
        cout << ans[i];
    }
    cout << '\n';
    return 0;
}

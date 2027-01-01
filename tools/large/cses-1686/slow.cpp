#include <bits/stdc++.h>
using namespace std;
// For each room not yet in a group: what it reaches and what reaches it. Then the best way from every group.
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, m;
    cin >> n >> m;
    vector<long long> k(n);
    for (auto& x : k) cin >> x;
    vector<vector<int>> g(n), r(n);
    for (int i = 0; i < m; i++) {
        int a, b; cin >> a >> b;
        g[a - 1].push_back(b - 1);
        r[b - 1].push_back(a - 1);
    }
    vector<int> comp(n, -1), seen(n, -1), back(n, -1), q;
    vector<long long> sum;
    for (int s = 0; s < n; s++) {
        if (comp[s] >= 0) continue;
        int c = sum.size();
        q.assign(1, s); seen[s] = s;
        for (size_t h = 0; h < q.size(); h++)
            for (int v : g[q[h]])
                if (seen[v] != s && comp[v] < 0) { seen[v] = s; q.push_back(v); }
        q.assign(1, s); back[s] = s; comp[s] = c; sum.push_back(k[s]);
        for (size_t h = 0; h < q.size(); h++)
            for (int v : r[q[h]])
                if (back[v] != s && seen[v] == s && comp[v] < 0) { back[v] = s; comp[v] = c; sum[c] += k[v]; q.push_back(v); }
    }
    int cs = sum.size();
    vector<vector<int>> d(cs);
    vector<int> in(cs), order;
    for (int u = 0; u < n; u++)
        for (int v : g[u])
            if (comp[u] != comp[v]) { d[comp[u]].push_back(comp[v]); in[comp[v]]++; }
    for (int i = 0; i < cs; i++) if (!in[i]) order.push_back(i);
    for (size_t h = 0; h < order.size(); h++)
        for (int v : d[order[h]]) if (!--in[v]) order.push_back(v);
    vector<long long> dp(cs);
    long long best = 0;
    for (int i = cs - 1; i >= 0; i--) {
        int u = order[i];
        long long t = 0;
        for (int v : d[u]) t = max(t, dp[v]);
        dp[u] = t + sum[u];
        best = max(best, dp[u]);
    }
    cout << best << "\n";
}

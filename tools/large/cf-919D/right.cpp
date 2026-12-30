#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, m; string s; cin >> n >> m >> s;
    vector<vector<int>> g(n);
    vector<int> in(n), order;
    while (m--) { int x, y; cin >> x >> y; g[x - 1].push_back(y - 1); in[y - 1]++; }
    vector<array<int, 26>> dp(n);
    for (int i = 0; i < n; i++) if (!in[i]) order.push_back(i);
    int ans = 0;
    for (int i = 0; i < (int)order.size(); i++) {
        int u = order[i];
        ans = max(ans, ++dp[u][s[u] - 'a']);
        for (int v : g[u]) {
            for (int c = 0; c < 26; c++) dp[v][c] = max(dp[v][c], dp[u][c]);
            if (--in[v] == 0) order.push_back(v);
        }
    }
    cout << ((int)order.size() < n ? -1 : ans) << "\n";
}

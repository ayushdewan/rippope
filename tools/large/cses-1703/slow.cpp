#include <bits/stdc++.h>
using namespace std;
// Find one route, then take away each of its cities in turn and search again, stopping when the last city is reached.
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, m; cin >> n >> m;
    vector<vector<int>> g(n + 1);
    for (int i = 0; i < m; i++) { int a, b; cin >> a >> b; g[a].push_back(b); }
    vector<int> par(n + 1), q;
    vector<char> seen(n + 1);
    auto search = [&](int ban) {
        fill(seen.begin(), seen.end(), 0);
        seen[1] = 1;
        q.assign(1, 1);
        for (size_t h = 0; h < q.size(); h++) {
            int u = q[h];
            for (int v : g[u])
                if (v != ban && !seen[v]) {
                    seen[v] = 1; par[v] = u; q.push_back(v);
                    if (v == n) return true;
                }
        }
        return false;
    };
    search(0);
    vector<int> route, ans;
    for (int u = n; u != 1; u = par[u]) route.push_back(u);
    ans.push_back(1);
    for (int u : route)
        if (u == n || !search(u)) ans.push_back(u);
    sort(ans.begin(), ans.end());
    cout << ans.size() << "\n";
    for (int u : ans) cout << u << ' ';
    cout << "\n";
}

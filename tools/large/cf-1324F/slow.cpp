#include <bits/stdc++.h>
using namespace std;
vector<vector<int>> g;
vector<int> a;
int dfs(int u, int from) {
    int sum = a[u];
    for (int v : g[u]) if (v != from) sum += max(0, dfs(v, u));
    return sum;
}
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; cin >> n;
    a.resize(n + 1); g.resize(n + 1);
    for (int i = 1; i <= n; i++) { cin >> a[i]; a[i] = a[i] ? 1 : -1; }
    for (int i = 1; i < n; i++) { int u, v; cin >> u >> v; g[u].push_back(v); g[v].push_back(u); }
    for (int i = 1; i <= n; i++) cout << dfs(i, 0) << ' ';
    cout << "\n";
}

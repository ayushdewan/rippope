#include <bits/stdc++.h>
using namespace std;
// The nearest coin of every node once, then every query walks up from both ends to where they meet.
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, q; cin >> n >> q;
    vector<int> d(n + 1, -1), todo;
    for (int i = 1; i <= n; i++) { int c; cin >> c; if (c) { d[i] = 0; todo.push_back(i); } }
    vector<vector<int>> g(n + 1);
    for (int i = 1; i < n; i++) { int a, b; cin >> a >> b; g[a].push_back(b); g[b].push_back(a); }
    for (size_t i = 0; i < todo.size(); i++)
        for (int v : g[todo[i]]) if (d[v] < 0) { d[v] = d[todo[i]] + 1; todo.push_back(v); }
    vector<int> par(n + 1, 0), dep(n + 1, 0), order{1};
    for (size_t i = 0; i < order.size(); i++) {
        int u = order[i];
        for (int v : g[u]) if (v != par[u]) { par[v] = u; dep[v] = dep[u] + 1; order.push_back(v); }
    }
    while (q--) {
        int a, b; cin >> a >> b;
        int steps = 0, best = INT_MAX;
        while (a != b) {
            if (dep[a] < dep[b]) swap(a, b);
            best = min(best, d[a]);
            a = par[a]; steps++;
        }
        best = min(best, d[a]);
        cout << steps + 2 * best << "\n";
    }
}

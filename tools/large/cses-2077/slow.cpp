#include <bits/stdc++.h>
using namespace std;

// A search from city 1, then every road that is not in its tree walks up and marks the cities below which it gets past.
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, m; cin >> n >> m;
    vector<vector<int>> adj(n + 1);
    for (int i = 0; i < m; i++) {
        int a, b; cin >> a >> b;
        adj[a].push_back(b);
        adj[b].push_back(a);
    }
    vector<int> parent(n + 1), when(n + 1), at(n + 1), stack = {1};
    vector<pair<int, int>> back;
    int timer = 0;
    when[1] = ++timer;
    while (!stack.empty()) {
        int u = stack.back();
        if (at[u] == (int)adj[u].size()) { stack.pop_back(); continue; }
        int v = adj[u][at[u]++];
        if (!when[v]) {
            when[v] = ++timer;
            parent[v] = u;
            stack.push_back(v);
        } else if (v != parent[u] && when[v] < when[u]) back.push_back({u, v});
    }
    // past[x]: something under x, or x, has a road to a city above the parent of x.
    vector<char> past(n + 1, 0), necessary(n + 1, 0);
    for (auto [u, top] : back)
        for (int x = u; parent[x] != top; x = parent[x]) past[x] = 1;
    int children = 0;
    for (int x = 2; x <= n; x++) {
        if (parent[x] == 1) children++;
        else if (!past[x]) necessary[parent[x]] = 1;
    }
    if (children > 1) necessary[1] = 1;
    vector<int> found;
    for (int x = 1; x <= n; x++)
        if (necessary[x]) found.push_back(x);
    cout << found.size() << "\n";
    for (int x : found) cout << x << ' ';
    cout << "\n";
}

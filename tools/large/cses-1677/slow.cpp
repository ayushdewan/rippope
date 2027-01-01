#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, m, k; cin >> n >> m >> k;
    vector<vector<int>> adj(n + 1);
    for (int i = 0; i < m; i++) { int a, b; cin >> a >> b; adj[a].push_back(b); adj[b].push_back(a); }
    int comps = 0;
    vector<int> seen(n + 1, 0), q(n + 1);
    int stamp = 1;
    for (int s = 1; s <= n; s++) if (!seen[s]) {
        comps++; seen[s] = 1; int h = 0, t = 0; q[t++] = s;
        while (h < t) for (int v : adj[q[h++]]) if (!seen[v]) { seen[v] = 1; q[t++] = v; }
    }
    for (int i = 0; i < k; i++) {
        int a, b; cin >> a >> b;
        adj[a].erase(find(adj[a].begin(), adj[a].end(), b));
        adj[b].erase(find(adj[b].begin(), adj[b].end(), a));
        stamp++; seen[a] = stamp; int h = 0, t = 0; q[t++] = a;
        while (h < t && seen[b] != stamp) for (int v : adj[q[h++]]) if (seen[v] != stamp) { seen[v] = stamp; q[t++] = v; }
        if (seen[b] != stamp) comps++;
        cout << comps << (i + 1 < k ? " " : "\n");
    }
}

#include <bits/stdc++.h>
using namespace std;
// Augmenting paths from every node of one colour (Kuhn).
int n, stamp;
vector<vector<int>> adj;
vector<int> mate, seen;
bool grow(int u) {
    if (seen[u] == stamp) return false;
    seen[u] = stamp;
    for (int v : adj[u])
        if (!mate[v] || grow(mate[v])) { mate[v] = u; return true; }
    return false;
}
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    cin >> n;
    adj.resize(n + 1); mate.assign(n + 1, 0); seen.assign(n + 1, 0);
    for (int i = 1; i < n; i++) {
        int a, b; cin >> a >> b;
        adj[a].push_back(b);
        adj[b].push_back(a);
    }
    vector<int> colour(n + 1, -1), queue = {1};
    colour[1] = 0;
    for (int i = 0; i < (int)queue.size(); i++)
        for (int v : adj[queue[i]])
            if (colour[v] < 0) { colour[v] = colour[queue[i]] ^ 1; queue.push_back(v); }
    int ans = 0;
    for (int u = 1; u <= n; u++)
        if (colour[u] == 0) { stamp = u; ans += grow(u); }
    cout << ans << "\n";
}

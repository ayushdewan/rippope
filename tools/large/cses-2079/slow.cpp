#include <bits/stdc++.h>
using namespace std;

// Start at node 1 and step into the neighbour whose side holds more than half of the nodes, counting that side anew
// at every step (no further than needed to know).
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; cin >> n;
    vector<vector<int>> adj(n + 1);
    for (int i = 1; i < n; i++) {
        int a, b; cin >> a >> b;
        adj[a].push_back(b);
        adj[b].push_back(a);
    }
    int c = 1, from = 0;
    vector<pair<int, int>> queue;
    queue.reserve(n);
    while (true) {
        int next = 0;
        for (int v : adj[c]) {
            if (v == from) continue;
            queue.clear();
            queue.push_back({v, c});
            for (size_t at = 0; at < queue.size() && (int)queue.size() <= n / 2; at++) {
                auto [u, p] = queue[at];
                for (int w : adj[u])
                    if (w != p) queue.push_back({w, u});
            }
            if ((int)queue.size() > n / 2) { next = v; break; }
        }
        if (!next) break;
        from = c;
        c = next;
    }
    cout << c << "\n";
}

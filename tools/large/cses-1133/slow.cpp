#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    vector<vector<int>> adj(n + 1);
    for (int i = 0; i < n - 1; i++) {
        int a, b;
        cin >> a >> b;
        adj[a].push_back(b);
        adj[b].push_back(a);
    }
    // Run BFS from every node s to sum distances directly from the definition.
    vector<int> dist(n + 1);
    vector<int> q(n);
    for (int s = 1; s <= n; s++) {
        fill(dist.begin(), dist.end(), -1);
        int head = 0, tail = 0;
        dist[s] = 0;
        q[tail++] = s;
        long long total = 0;
        while (head < tail) {
            int u = q[head++];
            total += dist[u];
            for (int v : adj[u]) {
                if (dist[v] == -1) {
                    dist[v] = dist[u] + 1;
                    q[tail++] = v;
                }
            }
        }
        if (s > 1) cout << ' ';
        cout << total;
    }
    cout << '\n';
    return 0;
}

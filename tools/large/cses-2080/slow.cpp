#include <iostream>
#include <queue>
#include <vector>

using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n, k;
    if (!(cin >> n >> k)) return 0;

    vector<vector<int>> adj(n);
    for (int i = 0; i < n - 1; ++i) {
        int a, b;
        cin >> a >> b;
        --a;
        --b;
        adj[a].push_back(b);
        adj[b].push_back(a);
    }

    // Brute-force BFS from every node to count ordered pairs at distance k, then divide by 2.
    long long directed_paths = 0;
    vector<int> dist(n);
    queue<int> q;
    for (int s = 0; s < n; ++s) {
        fill(dist.begin(), dist.end(), -1);
        dist[s] = 0;
        q.push(s);
        while (!q.empty()) {
            int u = q.front();
            q.pop();
            if (dist[u] == k) {
                ++directed_paths;
                continue;
            }
            for (int v : adj[u]) {
                if (dist[v] == -1) {
                    dist[v] = dist[u] + 1;
                    q.push(v);
                }
            }
        }
    }

    cout << (directed_paths / 2) << '\n';
    return 0;
}

#include <algorithm>
#include <iostream>
#include <utility>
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

    if (k >= n) {
        cout << 0 << '\n';
        return 0;
    }

    // Iterative BFS to establish parent links and bottom-up order.
    vector<int> parent(n, -1);
    vector<int> order;
    order.reserve(n);
    order.push_back(0);
    for (size_t i = 0; i < order.size(); ++i) {
        int u = order[i];
        for (int v : adj[u]) {
            if (v == parent[u]) continue;
            parent[v] = u;
            order.push_back(v);
        }
    }

    // Small-to-large merging of reversed depth-count vectors:
    // vec[u][vec[u].size() - 1 - d] = number of nodes in u's subtree at depth d from u.
    vector<vector<int>> vec(n);
    long long ans = 0;

    for (int i = n - 1; i >= 0; --i) {
        int u = order[i];
        vec[u].push_back(1);
        for (int c : adj[u]) {
            if (c == parent[u]) continue;
            vec[c].push_back(0);  // shift depths in c's subtree by +1
            if (vec[u].size() < vec[c].size()) {
                vec[u].swap(vec[c]);
            }
            int su = (int)vec[u].size();
            int sc = (int)vec[c].size();
            int lim = min(sc - 1, k);
            for (int d = 0; d <= lim; ++d) {
                int need = k - d;
                if (need < su) {
                    ans += 1LL * vec[c][sc - 1 - d] * vec[u][su - 1 - need];
                }
            }
            for (int d = 0; d < sc; ++d) {
                vec[u][su - 1 - d] += vec[c][sc - 1 - d];
            }
            vector<int>().swap(vec[c]);
        }
    }

    cout << ans << '\n';
    return 0;
}

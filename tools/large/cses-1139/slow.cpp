#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    vector<int> c(n + 1);
    for (int i = 1; i <= n; ++i) cin >> c[i];
    vector<int> vals(c.begin() + 1, c.end());
    sort(vals.begin(), vals.end());
    for (int i = 1; i <= n; ++i) c[i] = lower_bound(vals.begin(), vals.end(), c[i]) - vals.begin();
    vector<vector<int>> adj(n + 1);
    for (int i = 0; i < n - 1; ++i) {
        int a, b;
        cin >> a >> b;
        adj[a].push_back(b);
        adj[b].push_back(a);
    }
    vector<int> parent(n + 1, 0), order{1};
    for (int i = 0; i < n; ++i) {
        int u = order[i];
        for (int v : adj[u])
            if (v != parent[u]) {
                parent[v] = u;
                order.push_back(v);
            }
    }
    vector<int> seen(n, 0), stk;
    for (int u = 1; u <= n; ++u) {
        int count = 0;
        stk = {u};
        while (!stk.empty()) {
            int x = stk.back();
            stk.pop_back();
            if (seen[c[x]] != u) {
                seen[c[x]] = u;
                ++count;
            }
            for (int y : adj[x])
                if (y != parent[x]) stk.push_back(y);
        }
        cout << count << (u < n ? " " : "\n");
    }
}

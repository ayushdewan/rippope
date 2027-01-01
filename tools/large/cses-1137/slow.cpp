#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n, q;
    if (!(cin >> n >> q)) return 0;
    vector<long long> val(n + 1);
    for (int i = 1; i <= n; ++i) cin >> val[i];

    vector<vector<int>> adj(n + 1);
    for (int i = 0; i < n - 1; ++i) {
        int a, b;
        cin >> a >> b;
        adj[a].push_back(b);
        adj[b].push_back(a);
    }

    vector<vector<int>> children(n + 1);
    vector<int> par(n + 1, 0);
    queue<int> bfs;
    bfs.push(1);
    par[1] = -1;
    while (!bfs.empty()) {
        int u = bfs.front();
        bfs.pop();
        for (int v : adj[u]) {
            if (v == par[u]) continue;
            par[v] = u;
            children[u].push_back(v);
            bfs.push(v);
        }
    }

    while (q--) {
        int type, s;
        cin >> type >> s;
        if (type == 1) {
            long long x;
            cin >> x;
            val[s] = x;
        } else {
            long long sum = 0;
            vector<int> stk = {s};
            while (!stk.empty()) {
                int u = stk.back();
                stk.pop_back();
                sum += val[u];
                for (int c : children[u]) stk.push_back(c);
            }
            cout << sum << '\n';
        }
    }
    return 0;
}

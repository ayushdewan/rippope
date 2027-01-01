#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    cin >> n >> q;
    vector<long long> val(n + 1), tree(n + 1);
    for (int i = 1; i <= n; ++i) cin >> val[i];
    vector<vector<int>> adj(n + 1);
    for (int i = 0; i < n - 1; ++i) {
        int a, b;
        cin >> a >> b;
        adj[a].push_back(b);
        adj[b].push_back(a);
    }
    // Preorder by an explicit stack, then subtree sizes from the back.
    vector<int> parent(n + 1), pos(n + 1), size(n + 1, 1), order, stk{1};
    while (!stk.empty()) {
        int u = stk.back();
        stk.pop_back();
        order.push_back(u);
        pos[u] = order.size();
        for (int v : adj[u])
            if (v != parent[u]) {
                parent[v] = u;
                stk.push_back(v);
            }
    }
    for (int i = n - 1; i > 0; --i) size[parent[order[i]]] += size[order[i]];

    auto add = [&](int i, long long d) {
        for (; i <= n; i += i & -i) tree[i] += d;
    };
    auto sum = [&](int i) {
        long long s = 0;
        for (; i > 0; i -= i & -i) s += tree[i];
        return s;
    };
    for (int u = 1; u <= n; ++u) add(pos[u], val[u]);
    while (q--) {
        int type, s;
        cin >> type >> s;
        if (type == 1) {
            long long x;
            cin >> x;
            add(pos[s], x - val[s]);
            val[s] = x;
        } else {
            cout << sum(pos[s] + size[s] - 1) - sum(pos[s] - 1) << "\n";
        }
    }
}

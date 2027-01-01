#include <bits/stdc++.h>
using namespace std;

static vector<int> find_centroids(int n, const vector<vector<int>>& adj) {
    vector<int> parent(n + 1, 0), order;
    order.reserve(n);
    order.push_back(1);
    for (int i = 0; i < n; ++i) {
        int u = order[i];
        for (int v : adj[u]) {
            if (v == parent[u]) continue;
            parent[v] = u;
            order.push_back(v);
        }
    }
    vector<int> sz(n + 1, 1);
    vector<int> centroids;
    for (int i = n - 1; i >= 0; --i) {
        int u = order[i];
        int max_part = n - sz[u];
        for (int v : adj[u]) {
            if (v == parent[u]) continue;
            max_part = max(max_part, sz[v]);
        }
        if (max_part <= n / 2) centroids.push_back(u);
        if (parent[u]) sz[parent[u]] += sz[u];
    }
    return centroids;
}

static int rooted_id(int n, int root, const vector<vector<int>>& adj, map<vector<int>, int>& mp) {
    vector<int> parent(n + 1, 0), order;
    order.reserve(n);
    order.push_back(root);
    for (int i = 0; i < n; ++i) {
        int u = order[i];
        for (int v : adj[u]) {
            if (v == parent[u]) continue;
            parent[v] = u;
            order.push_back(v);
        }
    }
    vector<int> id(n + 1, 0);
    for (int i = n - 1; i >= 0; --i) {
        int u = order[i];
        vector<int> ch;
        for (int v : adj[u]) {
            if (v == parent[u]) continue;
            ch.push_back(id[v]);
        }
        sort(ch.begin(), ch.end());
        auto [it, ins] = mp.emplace(move(ch), (int)mp.size() + 1);
        id[u] = it->second;
    }
    return id[root];
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int t;
    if (!(cin >> t)) return 0;
    while (t--) {
        int n;
        cin >> n;
        vector<vector<int>> adj1(n + 1), adj2(n + 1);
        for (int i = 0; i < n - 1; ++i) {
            int a, b;
            cin >> a >> b;
            adj1[a].push_back(b);
            adj1[b].push_back(a);
        }
        for (int i = 0; i < n - 1; ++i) {
            int a, b;
            cin >> a >> b;
            adj2[a].push_back(b);
            adj2[b].push_back(a);
        }
        auto c1 = find_centroids(n, adj1);
        auto c2 = find_centroids(n, adj2);
        if (c1.size() != c2.size()) {
            cout << "NO\n";
            continue;
        }
        map<vector<int>, int> mp;
        int id1 = rooted_id(n, c1[0], adj1, mp);
        bool same = false;
        for (int r : c2) {
            if (rooted_id(n, r, adj2, mp) == id1) {
                same = true;
                break;
            }
        }
        cout << (same ? "YES\n" : "NO\n");
    }
    return 0;
}

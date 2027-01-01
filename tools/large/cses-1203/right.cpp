#include <bits/stdc++.h>
using namespace std;

using ll = long long;
const ll INF = (1LL << 62);

struct Edge {
    int to;
    ll w;
};

vector<ll> dijkstra(int n, int src, const vector<vector<Edge>>& g) {
    vector<ll> dist(n + 1, INF);
    priority_queue<pair<ll, int>, vector<pair<ll, int>>, greater<pair<ll, int>>> pq;
    dist[src] = 0;
    pq.push({0, src});
    while (!pq.empty()) {
        auto [d, u] = pq.top();
        pq.pop();
        if (d != dist[u]) continue;
        for (const auto& e : g[u]) {
            if (d + e.w < dist[e.to]) {
                dist[e.to] = d + e.w;
                pq.push({dist[e.to], e.to});
            }
        }
    }
    return dist;
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n, m;
    if (!(cin >> n >> m)) return 0;

    vector<vector<Edge>> g(n + 1), rg(n + 1);
    for (int i = 0; i < m; i++) {
        int a, b;
        ll c;
        cin >> a >> b >> c;
        g[a].push_back({b, c});
        rg[b].push_back({a, c});
    }

    vector<ll> d1 = dijkstra(n, 1, g);
    vector<ll> dn = dijkstra(n, n, rg);
    ll best = d1[n];

    vector<int> nodes;
    for (int i = 1; i <= n; i++) {
        if (d1[i] < INF && dn[i] < INF && d1[i] + dn[i] == best) {
            nodes.push_back(i);
        }
    }

    sort(nodes.begin(), nodes.end(), [&](int u, int v) {
        if (d1[u] != d1[v]) return d1[u] < d1[v];
        return u < v;
    });

    int k = (int)nodes.size();
    vector<int> pos(n + 1, -1);
    for (int i = 0; i < k; i++) pos[nodes[i]] = i;

    vector<int> ans;
    int max_reach = 0;
    for (int i = 0; i < k; i++) {
        int u = nodes[i];
        if (max_reach <= i) {
            ans.push_back(u);
        }
        for (const auto& e : g[u]) {
            if (pos[e.to] != -1 && d1[u] + e.w + dn[e.to] == best) {
                if (pos[e.to] > max_reach) max_reach = pos[e.to];
            }
        }
    }

    sort(ans.begin(), ans.end());
    cout << ans.size() << '\n';
    for (size_t i = 0; i < ans.size(); i++) {
        if (i) cout << ' ';
        cout << ans[i];
    }
    cout << '\n';
    return 0;
}

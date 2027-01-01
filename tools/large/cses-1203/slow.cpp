#include <bits/stdc++.h>
using namespace std;
// Keep only the flights of cheapest routes, then leave out each city of one cheapest route and see whether the end is still reached.
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, m; cin >> n >> m;
    vector<vector<pair<int, int>>> g(n + 1);
    for (int i = 0; i < m; i++) { int a, b, c; cin >> a >> b >> c; g[a].push_back({b, c}); }
    vector<long long> dist(n + 1, LLONG_MAX);
    vector<int> from(n + 1, 0);
    priority_queue<pair<long long, int>, vector<pair<long long, int>>, greater<pair<long long, int>>> pq;
    dist[1] = 0; pq.push({0, 1});
    while (!pq.empty()) {
        auto [d, u] = pq.top(); pq.pop();
        if (d != dist[u]) continue;
        for (auto [v, w] : g[u]) if (d + w < dist[v]) { dist[v] = d + w; from[v] = u; pq.push({dist[v], v}); }
    }
    vector<vector<int>> dag(n + 1);
    for (int u = 1; u <= n; u++)
        if (dist[u] != LLONG_MAX)
            for (auto [v, w] : g[u]) if (dist[u] + w == dist[v]) dag[u].push_back(v);
    vector<int> route;
    for (int u = n; u != 1; u = from[u]) route.push_back(u);
    route.push_back(1);
    vector<int> answer, seen(n + 1, 0), stack;
    int round = 0;
    for (int x : route) {
        if (x == 1 || x == n) { answer.push_back(x); continue; }
        ++round;
        stack.assign(1, 1); seen[1] = round; seen[x] = round;
        bool reached = false;
        while (!stack.empty() && !reached) {
            int u = stack.back(); stack.pop_back();
            for (int v : dag[u]) if (seen[v] != round) {
                seen[v] = round;
                if (v == n) { reached = true; break; }
                stack.push_back(v);
            }
        }
        if (!reached) answer.push_back(x);
    }
    sort(answer.begin(), answer.end());
    answer.erase(unique(answer.begin(), answer.end()), answer.end());
    cout << answer.size() << "\n";
    for (int x : answer) cout << x << ' ';
    cout << "\n";
}

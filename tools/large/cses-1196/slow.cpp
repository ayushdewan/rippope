#include <bits/stdc++.h>
using namespace std;
// Correct the k cheapest prices of every city in queue order until nothing changes.
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, m, k; cin >> n >> m >> k;
    vector<vector<pair<int, int>>> g(n + 1);
    for (int i = 0; i < m; i++) { int a, b, c; cin >> a >> b >> c; g[a].push_back({b, c}); }
    // found[v]: the k cheapest prices seen so far; todo[v]: those not yet passed on
    vector<vector<long long>> found(n + 1), todo(n + 1);
    vector<char> queued(n + 1, 0);
    deque<int> q;
    found[1].push_back(0); todo[1].push_back(0); q.push_back(1); queued[1] = 1;
    vector<long long> now;
    while (!q.empty()) {
        int u = q.front(); q.pop_front(); queued[u] = 0;
        now.swap(todo[u]); todo[u].clear();
        for (auto [v, w] : g[u]) {
            for (long long d : now) {
                long long x = d + w;
                auto& f = found[v];
                if ((int)f.size() == k && x >= f.back()) continue;
                f.insert(upper_bound(f.begin(), f.end(), x), x);
                if ((int)f.size() > k) f.pop_back();
                todo[v].push_back(x);
                if (!queued[v]) { queued[v] = 1; q.push_back(v); }
            }
        }
    }
    for (int i = 0; i < k; i++) cout << found[n][i] << ' ';
    cout << "\n";
}

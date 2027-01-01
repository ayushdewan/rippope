#include <iostream>
#include <queue>
#include <utility>
#include <vector>

using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n, m, k;
    if (!(cin >> n >> m >> k)) return 0;

    vector<vector<pair<int, long long>>> adj(n + 1);
    for (int i = 0; i < m; ++i) {
        int a, b;
        long long c;
        cin >> a >> b >> c;
        adj[a].push_back({b, c});
    }

    using State = pair<long long, int>;
    priority_queue<State, vector<State>, greater<State>> pq;
    vector<priority_queue<long long>> best(n + 1);
    vector<int> popped(n + 1, 0);
    vector<long long> ans;
    ans.reserve(k);

    best[1].push(0);
    pq.push({0, 1});

    while (!pq.empty() && static_cast<int>(ans.size()) < k) {
        auto [d, u] = pq.top();
        pq.pop();
        if (popped[u] >= k) continue;
        popped[u]++;
        if (u == n) {
            ans.push_back(d);
            if (static_cast<int>(ans.size()) == k) break;
        }
        for (auto [v, w] : adj[u]) {
            long long nd = d + w;
            if (static_cast<int>(best[v].size()) < k) {
                best[v].push(nd);
                pq.push({nd, v});
            } else if (nd < best[v].top()) {
                best[v].pop();
                best[v].push(nd);
                pq.push({nd, v});
            }
        }
    }

    for (int i = 0; i < k; ++i) {
        if (i) cout << ' ';
        cout << ans[i];
    }
    cout << '\n';
    return 0;
}

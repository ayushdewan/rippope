#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    priority_queue<pair<int, int>> pq;
    long long sum = 0;
    for (int i = 1; i <= n; ++i) {
        int x;
        cin >> x;
        sum += x;
        if (x > 0) pq.push({x, i});
    }
    if (sum % 2 != 0) {
        cout << "IMPOSSIBLE\n";
        return 0;
    }
    vector<pair<int, int>> edges;
    edges.reserve(sum / 2);
    vector<pair<int, int>> buf;
    while (!pq.empty()) {
        auto [d, u] = pq.top();
        pq.pop();
        if ((int)pq.size() < d) {
            cout << "IMPOSSIBLE\n";
            return 0;
        }
        buf.clear();
        for (int i = 0; i < d; ++i) {
            auto [dj, v] = pq.top();
            pq.pop();
            edges.push_back({u, v});
            if (dj > 1) buf.push_back({dj - 1, v});
        }
        for (auto &p : buf) pq.push(p);
    }
    cout << edges.size() << '\n';
    for (auto [u, v] : edges) {
        cout << u << ' ' << v << '\n';
    }
    return 0;
}

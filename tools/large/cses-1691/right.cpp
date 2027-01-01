#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m;
    if (!(cin >> n >> m)) return 0;
    vector<vector<pair<int, int>>> adj(n + 1);
    vector<int> deg(n + 1, 0);
    for (int i = 0; i < m; ++i) {
        int a, b;
        cin >> a >> b;
        adj[a].push_back({b, i});
        adj[b].push_back({a, i});
        ++deg[a];
        ++deg[b];
    }
    for (int i = 1; i <= n; ++i) {
        if (deg[i] & 1) {
            cout << "IMPOSSIBLE\n";
            return 0;
        }
    }
    vector<char> used(m, 0);
    vector<int> head(n + 1, 0);
    vector<int> st = {1};
    vector<int> tour;
    tour.reserve(m + 1);
    while (!st.empty()) {
        int u = st.back();
        while (head[u] < (int)adj[u].size() && used[adj[u][head[u]].second]) {
            ++head[u];
        }
        if (head[u] < (int)adj[u].size()) {
            auto [v, id] = adj[u][head[u]++];
            used[id] = 1;
            st.push_back(v);
        } else {
            tour.push_back(u);
            st.pop_back();
        }
    }
    if ((int)tour.size() != m + 1) {
        cout << "IMPOSSIBLE\n";
        return 0;
    }
    for (int i = 0; i <= m; ++i) {
        if (i) cout << ' ';
        cout << tour[i];
    }
    cout << '\n';
    return 0;
}

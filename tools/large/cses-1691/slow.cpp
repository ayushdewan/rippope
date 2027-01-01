// Hierholzer that looks for the next unused street from the start of the list every time. Right, O(sum of degree^2).
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m;
    cin >> n >> m;
    vector<vector<pair<int, int>>> g(n + 1);
    for (int i = 0; i < m; ++i) {
        int a, b;
        cin >> a >> b;
        g[a].push_back({b, i});
        g[b].push_back({a, i});
    }
    for (int i = 1; i <= n; ++i)
        if (g[i].size() % 2) {
            cout << "IMPOSSIBLE\n";
            return 0;
        }
    vector<char> used(m, 0);
    vector<int> st = {1}, tour;
    while (!st.empty()) {
        int u = st.back();
        bool moved = false;
        for (auto [v, id] : g[u])
            if (!used[id]) {
                used[id] = 1;
                st.push_back(v);
                moved = true;
                break;
            }
        if (!moved) {
            tour.push_back(u);
            st.pop_back();
        }
    }
    if ((int)tour.size() != m + 1) {
        cout << "IMPOSSIBLE\n";
        return 0;
    }
    for (int i = 0; i <= m; ++i) cout << (i ? " " : "") << tour[i];
    cout << '\n';
}

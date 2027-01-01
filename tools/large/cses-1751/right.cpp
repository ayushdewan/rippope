#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n;
    if (!(cin >> n)) return 0;
    vector<int> t(n + 1);
    for (int i = 1; i <= n; ++i) cin >> t[i];

    vector<int> ans(n + 1, 0);
    vector<int> pos(n + 1, -1);
    vector<int> path;
    path.reserve(n);

    for (int i = 1; i <= n; ++i) {
        if (ans[i] != 0) continue;
        path.clear();
        int u = i;
        while (ans[u] == 0 && pos[u] == -1) {
            pos[u] = (int)path.size();
            path.push_back(u);
            u = t[u];
        }
        if (ans[u] != 0) {
            int base = ans[u];
            int m = (int)path.size();
            for (int k = 0; k < m; ++k) {
                ans[path[k]] = base + (m - k);
            }
        } else {
            int c = pos[u];
            int m = (int)path.size();
            int clen = m - c;
            for (int k = c; k < m; ++k) ans[path[k]] = clen;
            for (int k = 0; k < c; ++k) ans[path[k]] = clen + (c - k);
        }
        for (int v : path) pos[v] = -1;
    }

    for (int i = 1; i <= n; ++i) {
        if (i > 1) cout << ' ';
        cout << ans[i];
    }
    cout << '\n';
    return 0;
}

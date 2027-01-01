// For each planet without a kingdom: search forwards from it, then backwards among what was found. Right, O(k * (n + m)).
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m;
    cin >> n >> m;
    vector<vector<int>> g(n + 1), back(n + 1);
    for (int i = 0; i < m; ++i) {
        int a, b;
        cin >> a >> b;
        g[a].push_back(b);
        back[b].push_back(a);
    }
    vector<int> comp(n + 1, 0), seen(n + 1, 0), q;
    int k = 0;
    for (int s = 1; s <= n; ++s) {
        if (comp[s]) continue;
        ++k;
        q.assign(1, s);
        seen[s] = s;
        for (size_t h = 0; h < q.size(); ++h)
            for (int v : g[q[h]])
                if (!comp[v] && seen[v] != s) {
                    seen[v] = s;
                    q.push_back(v);
                }
        q.assign(1, s);
        comp[s] = k;
        for (size_t h = 0; h < q.size(); ++h)
            for (int v : back[q[h]])
                if (!comp[v] && seen[v] == s) {
                    comp[v] = k;
                    q.push_back(v);
                }
    }
    cout << k << '\n';
    for (int i = 1; i <= n; ++i) cout << (i > 1 ? " " : "") << comp[i];
    cout << '\n';
}

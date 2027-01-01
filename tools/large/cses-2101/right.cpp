#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, m, q;
    cin >> n >> m >> q;
    vector<int> par(n + 1), sz(n + 1, 1), when(n + 1, 0);
    iota(par.begin(), par.end(), 0);
    for (int d = 1; d <= m; d++) {
        int a, b;
        cin >> a >> b;
        while (par[a] != a) a = par[a];
        while (par[b] != b) b = par[b];
        if (a == b) continue;
        if (sz[a] < sz[b]) swap(a, b);
        par[b] = a;
        sz[a] += sz[b];
        when[b] = d;
    }
    while (q--) {
        int a, b;
        cin >> a >> b;
        int ans = 0;
        while (a != b) {
            if (par[a] == a && par[b] == b) { ans = -1; break; }
            if (par[b] == b || (par[a] != a && when[a] < when[b])) { ans = max(ans, when[a]); a = par[a]; }
            else { ans = max(ans, when[b]); b = par[b]; }
        }
        cout << ans << "\n";
    }
}

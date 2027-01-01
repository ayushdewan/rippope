#include <bits/stdc++.h>
using namespace std;
int main() {
    int n, m; cin >> n >> m;
    vector<array<int,3>> e(m); for (auto& x : e) cin >> x[1] >> x[2] >> x[0];
    sort(e.begin(), e.end());
    vector<int> c(n + 1); iota(c.begin(), c.end(), 0);
    long long t = 0; int used = 0;
    for (auto [w, a, b] : e) if (c[a] != c[b]) { int old = c[a], nw = c[b]; for (int i = 1; i <= n; i++) if (c[i] == old) c[i] = nw; t += w; used++; }
    if (used == n - 1) cout << t << "\n"; else cout << "IMPOSSIBLE\n";
}

#include <bits/stdc++.h>
using namespace std;
typedef long long ll;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int t; cin >> t;
    for (int tc = 1; tc <= t; tc++) {
        int n, q; cin >> n >> q;
        vector<ll> a(n + 1); for (int i = 1; i <= n; i++) cin >> a[i];
        ll ans = 0;
        while (q--) {
            char c; int x, y; cin >> c >> x >> y;
            if (c == 'U') { a[x] = y; continue; }
            ll sign = 1;
            for (int i = x; i <= y; i++) { ans += sign * a[i] * (i - x + 1); sign = -sign; }  // adds up every query anew
        }
        cout << "Case #" << tc << ": " << ans << "\n";
    }
}

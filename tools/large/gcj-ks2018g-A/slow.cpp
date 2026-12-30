#include <bits/stdc++.h>
using namespace std;
typedef long long ll;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int t; cin >> t;
    for (int tc = 1; tc <= t; tc++) {
        int n; cin >> n;
        vector<ll> a(n); for (auto &x : a) cin >> x;
        ll ans = 0;
        for (int x = 0; x < n; x++) for (int y = x + 1; y < n; y++) for (int z = y + 1; z < n; z++)
            if (a[x] == a[y] * a[z] || a[y] == a[x] * a[z] || a[z] == a[x] * a[y]) ans++;
        cout << "Case #" << tc << ": " << ans << "\n";
    }
}

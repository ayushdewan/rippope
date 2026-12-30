#include <bits/stdc++.h>
using namespace std;
typedef long long ll;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    const ll MOD = 1000000007;
    int t; cin >> t;
    for (int tc = 1; tc <= t; tc++) {
        ll n, m, X, Y, Z; cin >> n >> m >> X >> Y >> Z;
        vector<ll> A(m), s(n), c(n);
        for (auto &a : A) cin >> a;
        for (ll i = 0; i < n; i++) { s[i] = A[i % m]; A[i % m] = (X * A[i % m] + Y * (i + 1)) % Z; }
        ll ans = 0;
        for (int i = 0; i < n; i++) {  // the plain dp: look at every smaller sign before this one
            c[i] = 1;
            for (int j = 0; j < i; j++) if (s[j] < s[i]) { c[i] += c[j]; if (c[i] >= MOD) c[i] -= MOD; }
            ans = (ans + c[i]) % MOD;
        }
        cout << "Case #" << tc << ": " << ans << "\n";
    }
}

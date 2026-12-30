#include <bits/stdc++.h>
using namespace std;
typedef long long ll;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    const ll MOD = 1000000007;
    int t; cin >> t;
    for (int tc = 1; tc <= t; tc++) {
        ll n, m, X, Y, Z; cin >> n >> m >> X >> Y >> Z;
        vector<ll> A(m), s(n);
        for (auto &a : A) cin >> a;
        for (ll i = 0; i < n; i++) { s[i] = A[i % m]; A[i % m] = (X * A[i % m] + Y * (i + 1)) % Z; }
        vector<ll> v(s); sort(v.begin(), v.end()); v.erase(unique(v.begin(), v.end()), v.end());
        int k = v.size(); vector<ll> f(k + 1);  // Fenwick tree: how many increasing subsequences end in each value
        ll ans = 0;
        for (ll x : s) {
            int r = lower_bound(v.begin(), v.end(), x) - v.begin();
            ll c = 1;
            for (int i = r; i > 0; i -= i & -i) c += f[i];
            c %= MOD; ans += c;
            for (int i = r + 1; i <= k; i += i & -i) f[i] = (f[i] + c) % MOD;
        }
        cout << "Case #" << tc << ": " << ans % MOD << "\n";
    }
}

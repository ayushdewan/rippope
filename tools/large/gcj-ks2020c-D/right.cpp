#include <bits/stdc++.h>
using namespace std;
typedef long long ll;
struct Fenwick {
    vector<ll> f;
    Fenwick(int n) : f(n + 1) {}
    void add(int i, ll x) { for (; i < (int)f.size(); i += i & -i) f[i] += x; }
    ll sum(int i) { ll s = 0; for (; i > 0; i -= i & -i) s += f[i]; return s; }
};
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int t; cin >> t;
    for (int tc = 1; tc <= t; tc++) {
        int n, q; cin >> n >> q;
        vector<ll> a(n + 1); Fenwick one(n), many(n);  // sums of +-a and of +-a * i
        auto put = [&](int i, ll x) { ll s = i % 2 ? x : -x; one.add(i, s); many.add(i, s * i); };
        for (int i = 1; i <= n; i++) { cin >> a[i]; put(i, a[i]); }
        ll ans = 0;
        while (q--) {
            char c; int x, y; cin >> c >> x >> y;
            if (c == 'U') { put(x, y - a[x]); a[x] = y; }
            else { ll s = many.sum(y) - many.sum(x - 1) - (x - 1) * (one.sum(y) - one.sum(x - 1)); ans += x % 2 ? s : -s; }
        }
        cout << "Case #" << tc << ": " << ans << "\n";
    }
}

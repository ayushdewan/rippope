#include <bits/stdc++.h>
using namespace std;
typedef long long ll;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int t; cin >> t;
    for (int tc = 1; tc <= t; tc++) {
        int b; ll n; cin >> b >> n;
        vector<ll> m(b); for (auto &x : m) cin >> x;
        auto begun = [&](ll time) { ll c = 0; if (time >= 0) for (ll x : m) c += time / x + 1; return c; };  // haircuts begun up to then
        ll lo = 0, hi = n * 100000;
        while (lo < hi) { ll mid = (lo + hi) / 2; if (begun(mid) >= n) hi = mid; else lo = mid + 1; }
        ll left = n - begun(lo - 1); int who = 0;
        for (int i = 0; i < b; i++) if (lo % m[i] == 0 && --left == 0) { who = i + 1; break; }
        cout << "Case #" << tc << ": " << who << "\n";
    }
}

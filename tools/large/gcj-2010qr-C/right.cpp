#include <bits/stdc++.h>
using namespace std;
typedef long long ll;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int t; cin >> t;
    for (int tc = 1; tc <= t; tc++) {
        ll R, k; int n; cin >> R >> k >> n;
        vector<ll> g(n), sum(n); vector<int> next(n);
        for (auto &x : g) cin >> x;
        for (int i = 0; i < n; i++) {
            int j = i, c = 0;
            while (c < n && sum[i] + g[j] <= k) { sum[i] += g[j]; j = (j + 1) % n; c++; }
            next[i] = j;
        }
        vector<ll> seen(n, -1), money(n);  // ride number and money when this group was first at the front
        ll total = 0; int at = 0;
        for (ll r = 0; r < R; r++) {
            if (seen[at] >= 0) {  // the queue repeats itself from here on
                ll len = r - seen[at], times = (R - r) / len;
                total += times * (total - money[at]); r += times * len;
                for (; r < R; r++) { total += sum[at]; at = next[at]; }
                break;
            }
            seen[at] = r; money[at] = total;
            total += sum[at]; at = next[at];
        }
        cout << "Case #" << tc << ": " << total << "\n";
    }
}

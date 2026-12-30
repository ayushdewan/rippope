#include <bits/stdc++.h>
using namespace std;
typedef long long ll;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int t; cin >> t;
    vector<int> count(200001);
    for (int tc = 1; tc <= t; tc++) {
        int n; cin >> n;
        vector<ll> a(n); for (auto &x : a) cin >> x;
        sort(a.begin(), a.end());
        ll z = upper_bound(a.begin(), a.end(), 0) - a.begin();
        ll ans = z * (z - 1) / 2 * (n - z) + z * (z - 1) * (z - 2) / 6;  // two zeros and anything
        for (int j = n - 1; j >= z; j--) {  // count: the numbers right of j
            for (int i = z; i < j && a[i] * a[j] <= 200000; i++) ans += count[a[i] * a[j]];
            count[a[j]]++;
        }
        for (int j = z; j < n; j++) count[a[j]] = 0;
        cout << "Case #" << tc << ": " << ans << "\n";
    }
}

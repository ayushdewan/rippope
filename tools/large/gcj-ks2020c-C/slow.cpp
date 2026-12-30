#include <bits/stdc++.h>
using namespace std;
typedef long long ll;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int t; cin >> t;
    for (int tc = 1; tc <= t; tc++) {
        int n; cin >> n;
        vector<int> a(n); for (auto &x : a) cin >> x;
        ll ans = 0;
        for (int i = 0; i < n; i++) {  // every subarray
            int sum = 0;
            for (int j = i; j < n; j++) { sum += a[j]; if (sum >= 0) { int s = sqrt(sum); if (s * s == sum) ans++; } }
        }
        cout << "Case #" << tc << ": " << ans << "\n";
    }
}

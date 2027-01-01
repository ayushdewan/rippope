#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    vector<long long> pref(n + 1, 0);
    for (int i = 1; i <= n; ++i) {
        long long x;
        cin >> x;
        pref[i] = pref[i - 1] + x;
    }
    long long ans = LLONG_MIN;
    for (int l = 0; l < n; ++l) {
        for (int r = l + 1; r <= n; ++r) {
            ans = max(ans, pref[r] - pref[l]);
        }
    }
    cout << ans << '\n';
    return 0;
}

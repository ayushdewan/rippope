#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; cin >> n;
    vector<array<int, 3>> v(n);
    for (auto& x : v) cin >> x[1] >> x[0] >> x[2];
    sort(v.begin(), v.end());
    vector<long long> dp(n);
    long long ans = 0;
    for (int i = 0; i < n; i++) {
        long long best = 0;
        for (int j = 0; j < i; j++)
            if (v[j][0] < v[i][1]) best = max(best, dp[j]);
        dp[i] = best + v[i][2];
        ans = max(ans, dp[i]);
    }
    cout << ans << "\n";
}

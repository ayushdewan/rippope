#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    long long x;
    cin >> n >> x;
    vector<long long> s(n + 1), f(n + 1), dp(n + 1);
    f[0] = x;
    for (int i = 1; i <= n; ++i) cin >> s[i];
    for (int i = 1; i <= n; ++i) cin >> f[i];
    for (int i = 1; i <= n; ++i) {
        long long best = LLONG_MAX;
        for (int j = 0; j < i; ++j) best = min(best, dp[j] + f[j] * s[i]);
        dp[i] = best;
    }
    cout << dp[n] << '\n';
}

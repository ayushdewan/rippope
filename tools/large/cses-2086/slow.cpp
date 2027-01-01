#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, k;
    if (!(cin >> n >> k)) return 0;
    vector<long long> P(n + 1, 0);
    for (int i = 1; i <= n; ++i) {
        long long x;
        cin >> x;
        P[i] = P[i - 1] + x;
    }
    const long long INF = (1LL << 62);
    vector<long long> dp(n + 1, INF), ndp(n + 1, INF);
    dp[0] = 0;
    for (int t = 1; t <= k; ++t) {
        fill(ndp.begin(), ndp.end(), INF);
        for (int i = t; i <= n; ++i) {
            long long best = INF;
            for (int j = t - 1; j < i; ++j) {
                long long s = P[i] - P[j];
                best = min(best, dp[j] + s * s);
            }
            ndp[i] = best;
        }
        swap(dp, ndp);
    }
    cout << dp[n] << '\n';
    return 0;
}

#include <bits/stdc++.h>
using namespace std;

static constexpr int MOD = 1000000007;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    vector<int> a(n);
    for (int &x : a) cin >> x;

    int M = 1;
    while (M <= n) M <<= 1;
    vector<int> dp(M, 0), ndp(M, 0);
    for (int x : a) {
        ndp = dp;
        for (int v = 0; v < M; ++v) {
            if (dp[v]) {
                int nv = v & x;
                ndp[nv] += dp[v];
                if (ndp[nv] >= MOD) ndp[nv] -= MOD;
            }
        }
        ndp[x] += 1;
        if (ndp[x] >= MOD) ndp[x] -= MOD;
        dp.swap(ndp);
    }

    for (int k = 0; k <= n; ++k) {
        if (k) cout << ' ';
        cout << dp[k];
    }
    cout << '\n';
    return 0;
}

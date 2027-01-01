#include <bits/stdc++.h>
using namespace std;

static constexpr int MOD = 1000000007;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    int B = 1;
    while ((1 << B) <= n) ++B;
    int M = 1 << B;

    vector<int> sup(M, 0);
    for (int i = 0; i < n; ++i) {
        int x;
        cin >> x;
        ++sup[x];
    }

    // Superset SOS DP: sup[mask] = count of elements x with (x & mask) == mask
    for (int b = 0; b < B; ++b) {
        int bit = 1 << b;
        for (int mask = 0; mask < M; ++mask) {
            if (!(mask & bit)) sup[mask] += sup[mask | bit];
        }
    }

    vector<int> pw2(n + 1, 1);
    for (int i = 1; i <= n; ++i) {
        pw2[i] = pw2[i - 1] * 2;
        if (pw2[i] >= MOD) pw2[i] -= MOD;
    }

    vector<int> f(M, 0);
    for (int mask = 0; mask < M; ++mask) {
        int v = pw2[sup[mask]] - 1;
        if (v < 0) v += MOD;
        f[mask] = v;
    }

    // Inverse superset SOS DP (Mobius inversion)
    for (int b = 0; b < B; ++b) {
        int bit = 1 << b;
        for (int mask = 0; mask < M; ++mask) {
            if (!(mask & bit)) {
                f[mask] -= f[mask | bit];
                if (f[mask] < 0) f[mask] += MOD;
            }
        }
    }

    for (int k = 0; k <= n; ++k) {
        if (k) cout << ' ';
        cout << f[k];
    }
    cout << '\n';
    return 0;
}

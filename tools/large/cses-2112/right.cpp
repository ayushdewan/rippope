#include <bits/stdc++.h>
using namespace std;

static constexpr int MOD = 998244353;
static constexpr int ROOT = 3;

static long long mod_pow(long long a, long long e) {
    long long r = 1;
    while (e > 0) {
        if (e & 1) r = (r * a) % MOD;
        a = (a * a) % MOD;
        e >>= 1;
    }
    return r;
}

static void ntt(vector<int>& a, bool invert) {
    int n = (int)a.size();
    for (int i = 1, j = 0; i < n; i++) {
        int bit = n >> 1;
        for (; j & bit; bit >>= 1) j ^= bit;
        j ^= bit;
        if (i < j) swap(a[i], a[j]);
    }
    for (int len = 2; len <= n; len <<= 1) {
        long long wlen = mod_pow(ROOT, (MOD - 1) / len);
        if (invert) wlen = mod_pow(wlen, MOD - 2);
        for (int i = 0; i < n; i += len) {
            long long w = 1;
            int half = len >> 1;
            for (int j = 0; j < half; j++) {
                int u = a[i + j];
                int v = (int)((a[i + j + half] * w) % MOD);
                int x = u + v;
                if (x >= MOD) x -= MOD;
                int y = u - v;
                if (y < 0) y += MOD;
                a[i + j] = x;
                a[i + j + half] = y;
                w = (w * wlen) % MOD;
            }
        }
    }
    if (invert) {
        long long inv_n = mod_pow(n, MOD - 2);
        for (int& x : a) x = (int)((x * inv_n) % MOD);
    }
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    string s;
    if (!(cin >> s)) return 0;
    int n = (int)s.size();

    int sz = 1;
    while (sz < 2 * n - 1) sz <<= 1;

    vector<int> a(sz, 0), b(sz, 0);
    for (int i = 0; i < n; i++) {
        if (s[i] == '1') {
            a[i] = 1;
            b[n - 1 - i] = 1;
        }
    }

    ntt(a, false);
    ntt(b, false);
    for (int i = 0; i < sz; i++) {
        a[i] = (int)((1LL * a[i] * b[i]) % MOD);
    }
    ntt(a, true);

    for (int k = 1; k < n; k++) {
        if (k > 1) cout << ' ';
        cout << a[n - 1 + k];
    }
    cout << '\n';
    return 0;
}

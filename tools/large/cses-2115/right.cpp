#include <bits/stdc++.h>
using namespace std;

template <uint32_t MOD, uint32_t G>
struct NTT {
    static uint32_t modpow(uint32_t a, uint64_t e) {
        uint64_t r = 1, b = a;
        while (e) {
            if (e & 1) r = (r * b) % MOD;
            b = (b * b) % MOD;
            e >>= 1;
        }
        return (uint32_t)r;
    }

    static void ntt(vector<uint32_t>& a, bool invert) {
        int n = (int)a.size();
        for (int i = 1, j = 0; i < n; ++i) {
            int bit = n >> 1;
            for (; j & bit; bit >>= 1) j ^= bit;
            j ^= bit;
            if (i < j) swap(a[i], a[j]);
        }
        for (int len = 2; len <= n; len <<= 1) {
            uint32_t wlen = modpow(G, (MOD - 1) / len);
            if (invert) wlen = modpow(wlen, MOD - 2);
            for (int i = 0; i < n; i += len) {
                uint64_t w = 1;
                int half = len >> 1;
                for (int j = 0; j < half; ++j) {
                    uint32_t u = a[i + j];
                    uint32_t v = (uint32_t)((a[i + j + half] * w) % MOD);
                    uint32_t s = u + v;
                    if (s >= MOD) s -= MOD;
                    uint32_t d = (u >= v) ? (u - v) : (u + MOD - v);
                    a[i + j] = s;
                    a[i + j + half] = d;
                    w = (w * wlen) % MOD;
                }
            }
        }
        if (invert) {
            uint64_t inv_n = modpow((uint32_t)n, MOD - 2);
            for (uint32_t& x : a) x = (uint32_t)((x * inv_n) % MOD);
        }
    }

    static vector<uint32_t> multiply(const vector<uint32_t>& a, const vector<uint32_t>& b) {
        int need = (int)a.size() + (int)b.size() - 1;
        int sz = 1;
        while (sz < need) sz <<= 1;
        vector<uint32_t> fa(sz, 0), fb(sz, 0);
        copy(a.begin(), a.end(), fa.begin());
        copy(b.begin(), b.end(), fb.begin());
        ntt(fa, false);
        ntt(fb, false);
        for (int i = 0; i < sz; ++i) fa[i] = (uint32_t)(((uint64_t)fa[i] * fb[i]) % MOD);
        ntt(fa, true);
        fa.resize(need);
        return fa;
    }
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    string s;
    cin >> s;
    int n = (int)s.size();
    vector<uint32_t> c(n + 1, 0);
    int pref = 0;
    ++c[0];
    for (char ch : s) {
        if (ch == '1') ++pref;
        ++c[pref];
    }

    long long ans0 = 0;
    for (int i = 0; i <= pref; ++i) {
        ans0 += (long long)c[i] * (c[i] - 1) / 2;
    }

    vector<uint32_t> a(c.begin(), c.begin() + pref + 1);
    vector<uint32_t> b(a.rbegin(), a.rend());

    static constexpr uint32_t M1 = 998244353U;
    static constexpr uint32_t M2 = 469762049U;
    auto r1 = NTT<M1, 3>::multiply(a, b);
    auto r2 = NTT<M2, 3>::multiply(a, b);
    uint64_t inv_m1_mod_m2 = NTT<M2, 3>::modpow(M1 % M2, M2 - 2);

    cout << ans0;
    for (int k = 1; k <= n; ++k) {
        long long val = 0;
        if (k <= pref) {
            uint64_t x1 = r1[pref + k];
            uint64_t x2 = r2[pref + k];
            uint64_t diff = (x2 + M2 - (x1 % M2)) % M2;
            uint64_t t = (diff * inv_m1_mod_m2) % M2;
            val = (long long)(x1 + t * M1);
        }
        cout << ' ' << val;
    }
    cout << '\n';
    return 0;
}

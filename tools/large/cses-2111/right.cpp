#include <bits/stdc++.h>
using namespace std;

template <uint32_t MOD>
uint32_t power(uint64_t base, uint32_t exp) {
    uint64_t result = 1;
    for (; exp; exp >>= 1, base = base * base % MOD)
        if (exp & 1) result = result * base % MOD;
    return result;
}

template <uint32_t MOD>
void ntt(vector<uint32_t>& a, bool invert) {
    int n = a.size();
    for (int i = 1, j = 0; i < n; i++) {
        int bit = n >> 1;
        for (; j & bit; bit >>= 1) j ^= bit;
        j ^= bit;
        if (i < j) swap(a[i], a[j]);
    }
    vector<uint32_t> roots(n / 2);
    for (int len = 2; len <= n; len *= 2) {
        uint32_t step = power<MOD>(3, (MOD - 1) / len);
        if (invert) step = power<MOD>(step, MOD - 2);
        int half = len / 2;
        roots[0] = 1;
        for (int j = 1; j < half; j++) roots[j] = (uint64_t)roots[j - 1] * step % MOD;
        for (int i = 0; i < n; i += len)
            for (int j = 0; j < half; j++) {
                uint32_t u = a[i + j], v = (uint64_t)a[i + j + half] * roots[j] % MOD;
                a[i + j] = u + v < MOD ? u + v : u + v - MOD;
                a[i + j + half] = u >= v ? u - v : u + MOD - v;
            }
    }
    if (invert) {
        uint64_t inverse = power<MOD>(n, MOD - 2);
        for (auto& x : a) x = x * inverse % MOD;
    }
}

template <uint32_t MOD>
vector<uint32_t> convolve(vector<uint32_t> a, vector<uint32_t> b, int size) {
    a.resize(size);
    b.resize(size);
    ntt<MOD>(a, false);
    ntt<MOD>(b, false);
    for (int i = 0; i < size; i++) a[i] = (uint64_t)a[i] * b[i] % MOD;
    ntt<MOD>(a, true);
    return a;
}

int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    const uint32_t P = 998244353, Q = 469762049;
    int k, n, m;
    cin >> k >> n >> m;
    vector<uint32_t> a(k + 1), b(k + 1);
    for (int i = 0, x; i < n; i++) { cin >> x; a[x]++; }
    for (int i = 0, x; i < m; i++) { cin >> x; b[x]++; }
    int size = 1;
    while (size <= 2 * k) size *= 2;
    // a count can pass either modulus, so it is put together from two
    auto first = convolve<P>(a, b, size);
    auto second = convolve<Q>(a, b, size);
    uint64_t inverse = power<Q>(P % Q, Q - 2);
    for (int w = 2; w <= 2 * k; w++) {
        uint64_t r1 = first[w], r2 = second[w];
        uint64_t t = (r2 + Q - r1 % Q) % Q * inverse % Q;
        cout << r1 + t * P << (w < 2 * k ? " " : "\n");
    }
}

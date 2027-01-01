#include <bits/stdc++.h>
using namespace std;

static const long long MOD = 1000000007LL;

long long modpow(long long a, long long e) {
    long long r = 1;
    a %= MOD;
    while (e > 0) {
        if (e & 1) r = r * a % MOD;
        a = a * a % MOD;
        e >>= 1;
    }
    return r;
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    string s;
    if (!(cin >> s)) return 0;
    int n = (int)s.size();
    int cnt[26] = {};
    for (char c : s) cnt[c - 'a']++;
    vector<long long> fact(n + 1, 1);
    for (int i = 1; i <= n; ++i) fact[i] = fact[i - 1] * i % MOD;
    long long denom = 1;
    for (int c = 0; c < 26; ++c) denom = denom * fact[cnt[c]] % MOD;
    long long ans = fact[n] * modpow(denom, MOD - 2) % MOD;
    cout << ans << '\n';
    return 0;
}

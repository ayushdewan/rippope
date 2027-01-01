#include <bits/stdc++.h>
using namespace std;

struct SplitMix64 {
    static uint64_t splitmix64(uint64_t x) {
        x += 0x9e3779b97f4a7c15ULL;
        x = (x ^ (x >> 30)) * 0xbf58476d1ce4e5b9ULL;
        x = (x ^ (x >> 27)) * 0x94d049bb133111ebULL;
        return x ^ (x >> 31);
    }
    size_t operator()(long long x) const {
        static const uint64_t FIXED_RANDOM = chrono::steady_clock::now().time_since_epoch().count();
        return (size_t)splitmix64((uint64_t)x + FIXED_RANDOM);
    }
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n;
    long long x;
    cin >> n >> x;
    unordered_map<long long, long long, SplitMix64> cnt;
    cnt.reserve((size_t)n * 2 + 8);
    cnt.max_load_factor(0.7f);
    cnt[0] = 1;

    long long pref = 0, ans = 0;
    for (int i = 0; i < n; ++i) {
        long long a;
        cin >> a;
        pref += a;
        auto it = cnt.find(pref - x);
        if (it != cnt.end()) ans += it->second;
        ++cnt[pref];
    }
    cout << ans << '\n';
    return 0;
}

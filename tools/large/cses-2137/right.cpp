#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n;
    if (!(cin >> n)) return 0;
    int W = (n + 63) / 64;
    vector<uint64_t> bits(static_cast<size_t>(n) * W, 0);
    string row;
    row.reserve(n);
    for (int i = 0; i < n; ++i) {
        cin >> row;
        uint64_t* dst = bits.data() + static_cast<size_t>(i) * W;
        for (int j = 0; j < n; ++j) {
            if (row[j] == '1') {
                dst[j >> 6] |= (1ULL << (j & 63));
            }
        }
    }

    long long ans = 0;
    for (int i = 0; i < n; ++i) {
        const uint64_t* a = bits.data() + static_cast<size_t>(i) * W;
        for (int j = i + 1; j < n; ++j) {
            const uint64_t* b = bits.data() + static_cast<size_t>(j) * W;
            long long cnt = 0;
            for (int k = 0; k < W; ++k) {
                cnt += __builtin_popcountll(a[k] & b[k]);
            }
            ans += cnt * (cnt - 1) / 2;
        }
    }
    cout << ans << '\n';
    return 0;
}

#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n, k;
    cin >> n >> k;
    vector<int> a(n);
    for (int i = 0; i < n; ++i) cin >> a[i];

    vector<int> vals = a;
    sort(vals.begin(), vals.end());
    vals.erase(unique(vals.begin(), vals.end()), vals.end());
    int m = (int)vals.size();

    vector<int> c(n);
    for (int i = 0; i < n; ++i) {
        c[i] = (int)(lower_bound(vals.begin(), vals.end(), a[i]) - vals.begin()) + 1;
    }

    vector<int> bit(m + 1, 0);
    auto add = [&](int idx, int delta) {
        for (; idx <= m; idx += idx & -idx) bit[idx] += delta;
    };

    int max_pow = 1;
    while ((max_pow << 1) <= m) max_pow <<= 1;

    auto kth = [&](int target) {
        int pos = 0;
        for (int step = max_pow; step > 0; step >>= 1) {
            if (pos + step <= m && bit[pos + step] < target) {
                pos += step;
                target -= bit[pos];
            }
        }
        return pos + 1;
    };

    int target = (k + 1) / 2;
    bool first = true;
    for (int i = 0; i < n; ++i) {
        add(c[i], 1);
        if (i >= k) add(c[i - k], -1);
        if (i >= k - 1) {
            if (!first) cout << ' ';
            first = false;
            cout << vals[kth(target) - 1];
        }
    }
    cout << '\n';
    return 0;
}

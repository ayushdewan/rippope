#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m;
    if (!(cin >> n >> m)) return 0;
    int sz = 1;
    while (sz < n) sz <<= 1;
    vector<int> seg(2 * sz, 0);
    for (int i = 0; i < n; ++i) cin >> seg[sz + i];
    for (int i = sz - 1; i >= 1; --i) seg[i] = max(seg[2 * i], seg[2 * i + 1]);

    for (int j = 0; j < m; ++j) {
        int r;
        cin >> r;
        if (j) cout << ' ';
        if (seg[1] < r) {
            cout << 0;
            continue;
        }
        int u = 1;
        while (u < sz) {
            if (seg[2 * u] >= r) u = 2 * u;
            else u = 2 * u + 1;
        }
        int idx = u - sz + 1;
        cout << idx;
        seg[u] -= r;
        for (u >>= 1; u >= 1; u >>= 1) {
            seg[u] = max(seg[2 * u], seg[2 * u + 1]);
        }
    }
    cout << '\n';
    return 0;
}

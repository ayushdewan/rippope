#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    if (!(cin >> n >> q)) return 0;
    vector<long long> a(n + 1);
    for (int i = 1; i <= n; ++i) cin >> a[i];
    while (q--) {
        int type;
        cin >> type;
        if (type == 1) {
            int k;
            long long u;
            cin >> k >> u;
            a[k] = u;
        } else {
            int l, r;
            cin >> l >> r;
            long long cur = 0, best = 0;
            for (int i = l; i <= r; ++i) {
                cur += a[i];
                if (cur > best) best = cur;
            }
            cout << best << '\n';
        }
    }
    return 0;
}

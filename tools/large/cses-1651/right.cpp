#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    cin >> n >> q;
    vector<long long> x(n + 1);
    for (int i = 1; i <= n; ++i) cin >> x[i];
    vector<long long> bit(n + 2, 0);
    auto add = [&](int i, long long delta) {
        for (; i <= n; i += i & -i) bit[i] += delta;
    };
    auto sum = [&](int i) {
        long long res = 0;
        for (; i > 0; i -= i & -i) res += bit[i];
        return res;
    };
    while (q--) {
        int type;
        cin >> type;
        if (type == 1) {
            int a, b;
            long long u;
            cin >> a >> b >> u;
            add(a, u);
            if (b + 1 <= n) add(b + 1, -u);
        } else {
            int k;
            cin >> k;
            cout << x[k] + sum(k) << '\n';
        }
    }
    return 0;
}

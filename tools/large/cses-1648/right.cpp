#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, q; cin >> n >> q;
    vector<long long> value(n + 1), tree(n + 1);
    for (int i = 1; i <= n; i++) {
        cin >> value[i];
        tree[i] += value[i];
        if (i + (i & -i) <= n) tree[i + (i & -i)] += tree[i];
    }
    auto sum = [&](int i) {
        long long s = 0;
        for (; i > 0; i -= i & -i) s += tree[i];
        return s;
    };
    while (q--) {
        int kind, a, b; cin >> kind >> a >> b;
        if (kind == 1) {
            long long change = b - value[a];
            value[a] = b;
            for (int i = a; i <= n; i += i & -i) tree[i] += change;
        } else cout << sum(b) - sum(a - 1) << "\n";
    }
}

#include <bits/stdc++.h>
using namespace std;

struct Node {
    long long sum = 0;
    long long pref = 0;
};

inline Node combine(const Node& a, const Node& b) {
    return {a.sum + b.sum, max(a.pref, a.sum + b.pref)};
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    if (!(cin >> n >> q)) return 0;
    int sz = 1;
    while (sz < n) sz <<= 1;
    vector<Node> seg(2 * sz);
    for (int i = 0; i < n; ++i) {
        long long x;
        cin >> x;
        seg[sz + i] = {x, max(0LL, x)};
    }
    for (int i = sz - 1; i >= 1; --i) {
        seg[i] = combine(seg[2 * i], seg[2 * i + 1]);
    }
    while (q--) {
        int type;
        cin >> type;
        if (type == 1) {
            int k;
            long long u;
            cin >> k >> u;
            int p = sz + k - 1;
            seg[p] = {u, max(0LL, u)};
            for (p >>= 1; p >= 1; p >>= 1) {
                seg[p] = combine(seg[2 * p], seg[2 * p + 1]);
            }
        } else {
            int a, b;
            cin >> a >> b;
            Node resL{0, 0}, resR{0, 0};
            for (int l = sz + a - 1, r = sz + b - 1; l <= r; l >>= 1, r >>= 1) {
                if (l & 1) resL = combine(resL, seg[l++]);
                if (!(r & 1)) resR = combine(seg[r--], resR);
            }
            cout << combine(resL, resR).pref << '\n';
        }
    }
    return 0;
}

#include <bits/stdc++.h>
using namespace std;

struct Node {
    long long sum = 0, pref = 0, suff = 0, best = 0;
};

Node merge_node(const Node& a, const Node& b) {
    Node c;
    c.sum = a.sum + b.sum;
    c.pref = max(a.pref, a.sum + b.pref);
    c.suff = max(b.suff, b.sum + a.suff);
    c.best = max({a.best, b.best, a.suff + b.pref});
    return c;
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    if (!(cin >> n >> q)) return 0;
    int sz = 1;
    while (sz < n) sz <<= 1;
    vector<Node> seg(2 * sz);
    for (int i = 0; i < n; i++) {
        long long x;
        cin >> x;
        long long p = max(0LL, x);
        seg[sz + i] = {x, p, p, p};
    }
    for (int i = sz - 1; i >= 1; i--) {
        seg[i] = merge_node(seg[2 * i], seg[2 * i + 1]);
    }
    while (q--) {
        int a, b;
        cin >> a >> b;
        int l = a - 1 + sz, r = b - 1 + sz;
        Node resL, resR;
        while (l <= r) {
            if (l & 1) resL = merge_node(resL, seg[l++]);
            if (!(r & 1)) resR = merge_node(seg[r--], resR);
            l >>= 1;
            r >>= 1;
        }
        cout << merge_node(resL, resR).best << '\n';
    }
    return 0;
}

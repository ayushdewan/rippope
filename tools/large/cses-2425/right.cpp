#include <bits/stdc++.h>
using namespace std;

struct SegTree {
    int n;
    vector<int> mn, mx, lazy;

    SegTree(int n) : n(n), mn(4 * n + 5, 0), mx(4 * n + 5, 0), lazy(4 * n + 5, 0) {}

    void apply(int node, int val) {
        mn[node] += val;
        mx[node] += val;
        lazy[node] += val;
    }

    void push(int node) {
        if (lazy[node] != 0) {
            apply(node * 2, lazy[node]);
            apply(node * 2 + 1, lazy[node]);
            lazy[node] = 0;
        }
    }

    void update(int node, int l, int r, int ql, int qr, int val) {
        if (ql <= l && r <= qr) {
            apply(node, val);
            return;
        }
        push(node);
        int mid = (l + r) / 2;
        if (ql <= mid) update(node * 2, l, mid, ql, qr, val);
        if (qr > mid) update(node * 2 + 1, mid + 1, r, ql, qr, val);
        mn[node] = min(mn[node * 2], mn[node * 2 + 1]);
        mx[node] = max(mx[node * 2], mx[node * 2 + 1]);
    }
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    SegTree st(n);
    for (int i = 0; i < n; ++i) {
        int c, s;
        cin >> c >> s;
        st.update(1, 1, n, 1, c, s == 1 ? 1 : -1);
        if (st.mn[1] >= 0) cout << ">\n";
        else if (st.mx[1] <= 0) cout << "<\n";
        else cout << "?\n";
    }
    return 0;
}

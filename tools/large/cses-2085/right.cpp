#include <bits/stdc++.h>
using namespace std;

static constexpr long long INF = (long long)4e18;

struct Line {
    long long m, b;
    long long eval(long long x) const { return m * x + b; }
};

struct LiChao {
    int n;
    vector<long long> xs;
    vector<Line> tree;

    LiChao(const vector<long long>& coords) : n((int)coords.size()), xs(coords), tree(4 * n + 4, {0, INF}) {}

    void add_line(int idx, int l, int r, Line nl) {
        int mid = (l + r) >> 1;
        bool left_better = nl.eval(xs[l]) < tree[idx].eval(xs[l]);
        bool mid_better = nl.eval(xs[mid]) < tree[idx].eval(xs[mid]);
        if (mid_better) swap(tree[idx], nl);
        if (l == r) return;
        if (left_better != mid_better) {
            add_line(idx << 1, l, mid, nl);
        } else {
            add_line(idx << 1 | 1, mid + 1, r, nl);
        }
    }

    long long query(int idx, int l, int r, int pos) const {
        long long res = tree[idx].eval(xs[pos]);
        if (l == r) return res;
        int mid = (l + r) >> 1;
        if (pos <= mid) return min(res, query(idx << 1, l, mid, pos));
        return min(res, query(idx << 1 | 1, mid + 1, r, pos));
    }

    void add(long long m, long long b) {
        add_line(1, 0, n - 1, {m, b});
    }

    long long query_pos(int pos) const {
        return query(1, 0, n - 1, pos);
    }
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n;
    long long x;
    if (!(cin >> n >> x)) return 0;
    vector<long long> s(n), f(n);
    for (int i = 0; i < n; ++i) cin >> s[i];
    for (int i = 0; i < n; ++i) cin >> f[i];

    vector<long long> xs = s;
    sort(xs.begin(), xs.end());
    xs.erase(unique(xs.begin(), xs.end()), xs.end());

    LiChao lc(xs);
    lc.add(x, 0);

    long long ans = 0;
    for (int i = 0; i < n; ++i) {
        int pos = (int)(lower_bound(xs.begin(), xs.end(), s[i]) - xs.begin());
        long long dp = lc.query_pos(pos);
        if (i == n - 1) {
            ans = dp;
        } else {
            lc.add(f[i], dp);
        }
    }

    cout << ans << '\n';
    return 0;
}

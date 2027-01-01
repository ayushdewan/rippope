#include <bits/stdc++.h>
using namespace std;

struct BIT {
    int n;
    vector<int> tree;
    explicit BIT(int n) : n(n), tree(n + 1, 0) {}
    void add(int i, int delta) {
        for (; i <= n; i += i & -i) tree[i] += delta;
    }
    int sum(int i) const {
        int res = 0;
        for (; i > 0; i -= i & -i) res += tree[i];
        return res;
    }
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n, q;
    if (!(cin >> n >> q)) return 0;
    vector<int> x(n + 1);
    vector<int> vals;
    vals.reserve(n);
    for (int i = 1; i <= n; ++i) {
        cin >> x[i];
        vals.push_back(x[i]);
    }
    sort(vals.begin(), vals.end());
    vals.erase(unique(vals.begin(), vals.end()), vals.end());
    for (int i = 1; i <= n; ++i) {
        x[i] = static_cast<int>(lower_bound(vals.begin(), vals.end(), x[i]) - vals.begin());
    }

    vector<vector<pair<int, int>>> by_r(n + 1);
    for (int i = 0; i < q; ++i) {
        int a, b;
        cin >> a >> b;
        by_r[b].push_back({a, i});
    }

    BIT bit(n);
    vector<int> last(vals.size(), 0);
    vector<int> ans(q, 0);
    for (int r = 1; r <= n; ++r) {
        int v = x[r];
        if (last[v] != 0) bit.add(last[v], -1);
        last[v] = r;
        bit.add(r, 1);
        int total = bit.sum(r);
        for (auto [l, id] : by_r[r]) {
            ans[id] = total - bit.sum(l - 1);
        }
    }

    for (int i = 0; i < q; ++i) {
        cout << ans[i] << '\n';
    }
    return 0;
}

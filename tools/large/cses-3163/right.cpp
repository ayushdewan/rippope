#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, q; cin >> n >> q;
    vector<int> x(n);
    for (int& v : x) cin >> v;
    vector<int> vals = x;
    sort(vals.begin(), vals.end());
    vals.erase(unique(vals.begin(), vals.end()), vals.end());
    int m = vals.size();
    struct Ask { int low, high, id, sign; };
    vector<vector<Ask>> at(n + 1);
    for (int i = 0; i < q; i++) {
        int a, b, c, d; cin >> a >> b >> c >> d;
        int low = lower_bound(vals.begin(), vals.end(), c) - vals.begin();
        int high = upper_bound(vals.begin(), vals.end(), d) - vals.begin();
        at[b].push_back({low, high, i, 1});
        at[a - 1].push_back({low, high, i, -1});
    }
    vector<int> tree(m + 1), answer(q);
    auto sum = [&](int k) { int s = 0; for (; k; k &= k - 1) s += tree[k]; return s; };
    for (int p = 1; p <= n; p++) {
        int r = lower_bound(vals.begin(), vals.end(), x[p - 1]) - vals.begin() + 1;
        for (; r <= m; r += r & -r) tree[r]++;
        for (const Ask& e : at[p]) answer[e.id] += e.sign * (sum(e.high) - sum(e.low));
    }
    for (int v : answer) cout << v << "\n";
}

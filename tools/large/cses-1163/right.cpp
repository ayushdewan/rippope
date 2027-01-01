#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int x, n;
    if (!(cin >> x >> n)) return 0;
    vector<int> p(n);
    vector<pair<int, int>> pts;
    pts.reserve(n + 2);
    pts.push_back({0, -1});
    pts.push_back({x, -1});
    for (int i = 0; i < n; ++i) {
        cin >> p[i];
        pts.push_back({p[i], i});
    }
    sort(pts.begin(), pts.end());
    int m = (int)pts.size();
    vector<int> pos_in_sorted(n);
    vector<int> prv(m), nxt(m);
    int best = 0;
    for (int i = 0; i < m; ++i) {
        prv[i] = i - 1;
        nxt[i] = i + 1;
        if (pts[i].second != -1) pos_in_sorted[pts[i].second] = i;
        if (i > 0) best = max(best, pts[i].first - pts[i - 1].first);
    }
    vector<int> ans(n);
    for (int i = n - 1; i >= 0; --i) {
        ans[i] = best;
        int idx = pos_in_sorted[i];
        int l = prv[idx], r = nxt[idx];
        nxt[l] = r;
        prv[r] = l;
        best = max(best, pts[r].first - pts[l].first);
    }
    for (int i = 0; i < n; ++i) {
        if (i) cout << ' ';
        cout << ans[i];
    }
    cout << '\n';
    return 0;
}

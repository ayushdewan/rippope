#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, m; cin >> n >> m;
    vector<pair<int, int>> res(n);
    for (auto& p : res) cin >> p.first >> p.second;
    sort(res.begin(), res.end());
    int ans = 0;
    while (m--) {
        int x, y; cin >> x >> y;
        int best = INT_MAX;
        int at = lower_bound(res.begin(), res.end(), make_pair(x, 0)) - res.begin();
        for (int i = at; i < n && res[i].first - x < best && best > ans; i++)
            best = min(best, res[i].first - x + abs(res[i].second - y));
        for (int i = at - 1; i >= 0 && x - res[i].first < best && best > ans; i--)
            best = min(best, x - res[i].first + abs(res[i].second - y));
        ans = max(ans, best);
    }
    cout << ans << "\n";
}

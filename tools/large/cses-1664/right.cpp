#include <bits/stdc++.h>
using namespace std;

static constexpr int MAXT = 1000000;
static constexpr int LOG = 18;
static int up[LOG][MAXT + 2];

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    if (!(cin >> n >> q)) return 0;
    const int INF = MAXT + 1;
    int max_a = 0;
    vector<pair<int, int>> mv(n);
    for (int i = 0; i < n; ++i) {
        cin >> mv[i].first >> mv[i].second;
        if (mv[i].first > max_a) max_a = mv[i].first;
    }
    fill(up[0], up[0] + max_a + 2, INF);
    for (auto [a, b] : mv) {
        if (b < up[0][a]) up[0][a] = b;
    }
    for (int t = max_a - 1; t >= 1; --t) {
        if (up[0][t + 1] < up[0][t]) up[0][t] = up[0][t + 1];
    }
    int max_k = 0;
    int lim[LOG];
    lim[0] = max_a;
    for (int k = 1; k < LOG; ++k) {
        int prev_lim = lim[k - 1];
        int cur_lim = 0;
        for (int t = 1; t <= prev_lim; ++t) {
            int mid = up[k - 1][t];
            if (mid <= prev_lim) {
                up[k][t] = up[k - 1][mid];
                cur_lim = t;
            } else {
                break;
            }
        }
        lim[k] = cur_lim;
        if (cur_lim == 0) break;
        max_k = k;
    }
    while (q--) {
        int a, b;
        cin >> a >> b;
        int cur = a, ans = 0;
        for (int k = max_k; k >= 0; --k) {
            if (cur <= lim[k] && up[k][cur] <= b) {
                cur = up[k][cur];
                ans += 1 << k;
            }
        }
        cout << ans << '\n';
    }
    return 0;
}

#include <bits/stdc++.h>
using namespace std;

static constexpr int MAXC = 1000000;
static constexpr int NEG_INF = -1000000000;

struct Event {
    int x, y, id; // id == -1 for reserved, >= 0 for free campsite index
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n, m;
    cin >> n >> m;
    vector<pair<int, int>> res(n), fre(m);
    for (int i = 0; i < n; ++i) cin >> res[i].first >> res[i].second;
    for (int i = 0; i < m; ++i) cin >> fre[i].first >> fre[i].second;

    vector<int> best(m, 2000000000);
    vector<int> bit(MAXC + 2);
    vector<Event> ev;
    ev.reserve(n + m);

    for (int fx = 0; fx < 2; ++fx) {
        for (int fy = 0; fy < 2; ++fy) {
            auto tx = [&](int x) { return fx ? (MAXC + 1 - x) : x; };
            auto ty = [&](int y) { return fy ? (MAXC + 1 - y) : y; };

            ev.clear();
            for (int i = 0; i < n; ++i) {
                ev.push_back({tx(res[i].first), ty(res[i].second), -1});
            }
            for (int i = 0; i < m; ++i) {
                ev.push_back({tx(fre[i].first), ty(fre[i].second), i});
            }
            sort(ev.begin(), ev.end(), [](const Event& a, const Event& b) {
                if (a.x != b.x) return a.x < b.x;
                if (a.y != b.y) return a.y < b.y;
                return a.id < b.id;
            });

            fill(bit.begin(), bit.end(), NEG_INF);
            for (const auto& e : ev) {
                if (e.id == -1) {
                    int val = e.x + e.y;
                    for (int i = e.y; i <= MAXC; i += i & -i) {
                        if (val > bit[i]) bit[i] = val;
                    }
                } else {
                    int mx = NEG_INF;
                    for (int i = e.y; i > 0; i -= i & -i) {
                        if (bit[i] > mx) mx = bit[i];
                    }
                    if (mx > NEG_INF) {
                        int d = (e.x + e.y) - mx;
                        if (d < best[e.id]) best[e.id] = d;
                    }
                }
            }
        }
    }

    int ans = 0;
    for (int d : best) ans = max(ans, d);
    cout << ans << '\n';
    return 0;
}

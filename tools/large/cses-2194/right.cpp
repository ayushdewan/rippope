#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    vector<pair<long long, long long>> p(n);
    for (auto& [x, y] : p) cin >> x >> y;
    sort(p.begin(), p.end());
    long long best = LLONG_MAX;
    set<pair<long long, long long>> near; // (y, x) of the points less than d to the left
    int left = 0;
    for (int i = 0; i < n; i++) {
        auto [x, y] = p[i];
        long long d = best == LLONG_MAX ? 4000000000LL : (long long)sqrtl(best) + 1;
        while (left < i && x - p[left].first > d) {
            near.erase({p[left].second, p[left].first});
            left++;
        }
        for (auto it = near.lower_bound({y - d, LLONG_MIN}); it != near.end() && it->first <= y + d; ++it) {
            long long dx = x - it->second, dy = y - it->first;
            // two far points may be more than a long long apart
            if (llabs(dx) <= d && llabs(dy) <= d && (double)dx * dx + (double)dy * dy < 9e18)
                best = min(best, dx * dx + dy * dy);
            d = best == LLONG_MAX ? d : min(d, (long long)sqrtl(best) + 1);
        }
        near.insert({y, x});
    }
    cout << best << "\n";
}

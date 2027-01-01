#include <bits/stdc++.h>
using namespace std;

// All pairs, after sorting by x, leaving off when x alone is already too far.
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; cin >> n;
    vector<pair<long long, long long>> p(n);
    for (auto& [x, y] : p) cin >> x >> y;
    sort(p.begin(), p.end());
    long long best = LLONG_MAX;
    for (int i = 0; i < n; i++)
        for (int j = i + 1; j < n; j++) {
            long long dx = p[j].first - p[i].first;
            if ((__int128)dx * dx >= best) break;
            long long dy = p[j].second - p[i].second;
            if ((double)dx * dx + (double)dy * dy < 9e18) best = min(best, dx * dx + dy * dy);
        }
    cout << best << "\n";
}

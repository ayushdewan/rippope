#include <bits/stdc++.h>
using namespace std;

// Havel-Hakimi on a list kept sorted by merging: one walk over all open players for every player.
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; cin >> n;
    vector<pair<int, int>> open, next, lowered;
    long long sum = 0;
    for (int i = 1; i <= n; i++) {
        int x; cin >> x;
        sum += x;
        if (x > 0) open.push_back({x, i});
    }
    if (sum % 2) { cout << "IMPOSSIBLE\n"; return 0; }
    auto more = [](const pair<int, int>& a, const pair<int, int>& b) { return a.first > b.first; };
    sort(open.begin(), open.end(), more);
    vector<pair<int, int>> games;
    while (!open.empty()) {
        auto [d, u] = open[0];
        if ((int)open.size() - 1 < d) { cout << "IMPOSSIBLE\n"; return 0; }
        lowered.clear();
        for (int i = 1; i <= d; i++) {
            games.push_back({u, open[i].second});
            if (open[i].first > 1) lowered.push_back({open[i].first - 1, open[i].second});
        }
        next.resize(lowered.size() + open.size() - d - 1);
        merge(lowered.begin(), lowered.end(), open.begin() + d + 1, open.end(), next.begin(), more);
        open.swap(next);
    }
    cout << games.size() << "\n";
    for (auto [a, b] : games) cout << a << ' ' << b << "\n";
}

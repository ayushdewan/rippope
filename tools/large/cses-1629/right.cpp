#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    vector<pair<int, int>> movies(n);
    for (int i = 0; i < n; ++i) {
        cin >> movies[i].second >> movies[i].first; // (end, start)
    }
    sort(movies.begin(), movies.end());
    int ans = 0, last_end = 0;
    for (auto [b, a] : movies) {
        if (a >= last_end) {
            ++ans;
            last_end = b;
        }
    }
    cout << ans << '\n';
    return 0;
}

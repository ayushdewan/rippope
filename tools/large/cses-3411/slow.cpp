#include <bits/stdc++.h>
using namespace std;

static string to_str(__int128 v) {
    if (v == 0) return "0";
    string s;
    while (v > 0) {
        s.push_back(char('0' + (int)(v % 10)));
        v /= 10;
    }
    reverse(s.begin(), s.end());
    return s;
}

// Direct O(n^2) sum over all pairs.
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    vector<long long> x(n), y(n);
    for (int i = 0; i < n; ++i) cin >> x[i] >> y[i];
    __int128 ans = 0;
    for (int i = 0; i < n; ++i) {
        for (int j = i + 1; j < n; ++j) {
            long long dx = x[i] - x[j];
            if (dx < 0) dx = -dx;
            long long dy = y[i] - y[j];
            if (dy < 0) dy = -dy;
            ans += dx + dy;
        }
    }
    cout << to_str(ans) << '\n';
    return 0;
}

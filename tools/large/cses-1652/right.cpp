#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    cin >> n >> q;
    vector<vector<int>> pref(n + 1, vector<int>(n + 1, 0));
    for (int y = 1; y <= n; ++y) {
        string row;
        cin >> row;
        for (int x = 1; x <= n; ++x) {
            pref[y][x] = (row[x - 1] == '*') + pref[y - 1][x] + pref[y][x - 1] - pref[y - 1][x - 1];
        }
    }
    while (q--) {
        int y1, x1, y2, x2;
        cin >> y1 >> x1 >> y2 >> x2;
        int ans = pref[y2][x2] - pref[y1 - 1][x2] - pref[y2][x1 - 1] + pref[y1 - 1][x1 - 1];
        cout << ans << '\n';
    }
    return 0;
}

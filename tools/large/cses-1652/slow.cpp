#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    if (!(cin >> n >> q)) return 0;
    vector<string> grid(n);
    for (int i = 0; i < n; ++i) cin >> grid[i];
    while (q--) {
        int y1, x1, y2, x2;
        cin >> y1 >> x1 >> y2 >> x2;
        int cnt = 0;
        for (int y = y1 - 1; y < y2; ++y) {
            for (int x = x1 - 1; x < x2; ++x) {
                if (grid[y][x] == '*') ++cnt;
            }
        }
        cout << cnt << '\n';
    }
    return 0;
}

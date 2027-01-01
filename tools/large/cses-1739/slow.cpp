#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n, q;
    if (!(cin >> n >> q)) return 0;

    vector<string> g(n);
    for (int i = 0; i < n; ++i) {
        cin >> g[i];
    }

    for (int k = 0; k < q; ++k) {
        int type;
        cin >> type;
        if (type == 1) {
            int y, x;
            cin >> y >> x;
            g[y - 1][x - 1] = (g[y - 1][x - 1] == '*') ? '.' : '*';
        } else {
            int y1, x1, y2, x2;
            cin >> y1 >> x1 >> y2 >> x2;
            int cnt = 0;
            for (int r = y1 - 1; r <= y2 - 1; ++r) {
                for (int c = x1 - 1; c <= x2 - 1; ++c) {
                    if (g[r][c] == '*') ++cnt;
                }
            }
            cout << cnt << '\n';
        }
    }
    return 0;
}

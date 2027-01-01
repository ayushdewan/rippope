#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    if (!(cin >> n >> q)) return 0;
    const int LOG = 19;
    vector<vector<int>> up(LOG, vector<int>(n + 1, 0));
    for (int i = 2; i <= n; ++i) {
        cin >> up[0][i];
    }
    for (int j = 1; j < LOG; ++j) {
        for (int i = 1; i <= n; ++i) {
            up[j][i] = up[j - 1][up[j - 1][i]];
        }
    }
    for (int qi = 0; qi < q; ++qi) {
        int x, k;
        cin >> x >> k;
        for (int j = 0; j < LOG && x != 0; ++j) {
            if (k & (1 << j)) x = up[j][x];
        }
        cout << (x == 0 ? -1 : x) << '\n';
    }
    return 0;
}

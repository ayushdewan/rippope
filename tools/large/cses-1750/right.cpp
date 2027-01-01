#include <bits/stdc++.h>
using namespace std;

static int up[30][200005];

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    if (!(cin >> n >> q)) return 0;
    for (int i = 1; i <= n; ++i) cin >> up[0][i];
    for (int j = 1; j < 30; ++j) {
        for (int i = 1; i <= n; ++i) {
            up[j][i] = up[j - 1][up[j - 1][i]];
        }
    }
    for (int qi = 0; qi < q; ++qi) {
        int x, k;
        cin >> x >> k;
        for (int j = 0; k > 0; ++j, k >>= 1) {
            if (k & 1) x = up[j][x];
        }
        cout << x << '\n';
    }
    return 0;
}

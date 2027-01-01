#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n, q;
    if (!(cin >> n >> q)) return 0;

    const int LOG = 19;
    vector<array<int, LOG>> up(n + 1);
    vector<int> depth(n + 1, 0);
    up[1].fill(1);

    for (int i = 2; i <= n; i++) {
        int p;
        cin >> p;
        up[i][0] = p;
        depth[i] = depth[p] + 1;
        for (int k = 1; k < LOG; k++) {
            up[i][k] = up[up[i][k - 1]][k - 1];
        }
    }

    while (q--) {
        int a, b;
        cin >> a >> b;
        if (depth[a] < depth[b]) swap(a, b);
        int diff = depth[a] - depth[b];
        for (int k = 0; k < LOG; k++) {
            if (diff & (1 << k)) a = up[a][k];
        }
        if (a == b) {
            cout << a << '\n';
            continue;
        }
        for (int k = LOG - 1; k >= 0; k--) {
            if (up[a][k] != up[b][k]) {
                a = up[a][k];
                b = up[b][k];
            }
        }
        cout << up[a][0] << '\n';
    }
    return 0;
}

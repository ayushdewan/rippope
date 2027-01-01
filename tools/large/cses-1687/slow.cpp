#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    if (!(cin >> n >> q)) return 0;
    vector<int> boss(n + 1, 0);
    for (int i = 2; i <= n; ++i) cin >> boss[i];
    for (int qi = 0; qi < q; ++qi) {
        int x, k;
        cin >> x >> k;
        while (k > 0 && x != 0) {
            x = boss[x];
            --k;
        }
        cout << (x == 0 ? -1 : x) << '\n';
    }
    return 0;
}

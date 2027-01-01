#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n;
    if (!(cin >> n)) return 0;
    vector<string> g(n);
    for (int i = 0; i < n; ++i) cin >> g[i];

    long long ans = 0;
    for (int r1 = 0; r1 < n; ++r1) {
        for (int r2 = r1 + 1; r2 < n; ++r2) {
            for (int c1 = 0; c1 < n; ++c1) {
                if (g[r1][c1] != '1' || g[r2][c1] != '1') continue;
                for (int c2 = c1 + 1; c2 < n; ++c2) {
                    if (g[r1][c2] == '1' && g[r2][c2] == '1') {
                        ++ans;
                    }
                }
            }
        }
    }
    cout << ans << '\n';
    return 0;
}

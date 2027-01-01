#include <bits/stdc++.h>
using namespace std;

// Independent witness: 2D prefix sums checking every (r1, c1, r2, c2) rectangle directly.
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n, m;
    if (!(cin >> n >> m)) return 0;
    vector<string> g(n);
    for (int i = 0; i < n; ++i) cin >> g[i];

    vector<vector<int>> pref(n + 1, vector<int>(m + 1, 0));
    for (int r = 1; r <= n; ++r) {
        for (int c = 1; c <= m; ++c) {
            pref[r][c] = pref[r - 1][c] + pref[r][c - 1] - pref[r - 1][c - 1] + (g[r - 1][c - 1] == '*');
        }
    }

    vector<vector<int>> ans(n + 1, vector<int>(m + 1, 0));
    for (int r1 = 1; r1 <= n; ++r1) {
        for (int r2 = r1; r2 <= n; ++r2) {
            for (int c1 = 1; c1 <= m; ++c1) {
                for (int c2 = c1; c2 <= m; ++c2) {
                    int trees = pref[r2][c2] - pref[r1 - 1][c2] - pref[r2][c1 - 1] + pref[r1 - 1][c1 - 1];
                    if (trees == 0) {
                        ans[r2 - r1 + 1][c2 - c1 + 1]++;
                    } else {
                        break; // expanding c2 further will still include this tree
                    }
                }
            }
        }
    }

    for (int h = 1; h <= n; ++h) {
        for (int w = 1; w <= m; ++w) {
            if (w > 1) cout << ' ';
            cout << ans[h][w];
        }
        cout << '\n';
    }
    return 0;
}

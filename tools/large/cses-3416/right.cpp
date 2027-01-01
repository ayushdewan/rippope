#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n, k;
    cin >> n >> k;
    vector<vector<uint32_t>> grid(n, vector<uint32_t>(n));
    for (int i = 0; i < n; ++i) {
        string s;
        cin >> s;
        for (int j = 0; j < n; ++j) {
            grid[i][j] = 1u << (s[j] - 'A');
        }
    }

    uint32_t full = (1u << k) - 1u;
    uint32_t col_mask[505];
    uint32_t front_or[505];
    long long ans = 0;

    for (int r1 = 0; r1 < n; ++r1) {
        memset(col_mask, 0, sizeof(uint32_t) * n);
        for (int r2 = r1; r2 < n; ++r2) {
            const uint32_t* row = grid[r2].data();
            uint32_t all_or = 0;
            for (int c = 0; c < n; ++c) {
                uint32_t m = col_mask[c] | row[c];
                col_mask[c] = m;
                all_or |= m;
            }
            if (all_or != full) continue;

            int l = 0, fsz = 0;
            uint32_t back_or = 0;
            for (int r = 0; r < n; ++r) {
                back_or |= col_mask[r];
                while (l <= r && ((fsz ? front_or[fsz - 1] : 0u) | back_or) == full) {
                    if (fsz == 0) {
                        front_or[0] = col_mask[r];
                        for (int i = r - 1; i >= l; --i) {
                            front_or[r - i] = front_or[r - i - 1] | col_mask[i];
                        }
                        fsz = r - l + 1;
                        back_or = 0;
                    }
                    --fsz;
                    ++l;
                }
                ans += l;
            }
        }
    }

    cout << ans << '\n';
    return 0;
}

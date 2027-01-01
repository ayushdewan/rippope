#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, k;
    if (!(cin >> n >> k)) return 0;
    vector<long long> ans(k, 0);
    string prev_row, cur_row;
    vector<int> prev_dp(n, 0), cur_dp(n, 0);
    for (int r = 0; r < n; ++r) {
        cin >> cur_row;
        for (int c = 0; c < n; ++c) {
            int val = 1;
            if (r > 0 && c > 0 &&
                cur_row[c] == prev_row[c] &&
                cur_row[c] == cur_row[c - 1] &&
                cur_row[c] == prev_row[c - 1]) {
                val = 1 + min({prev_dp[c], cur_dp[c - 1], prev_dp[c - 1]});
            }
            cur_dp[c] = val;
            ans[cur_row[c] - 'A'] += val;
        }
        prev_row.swap(cur_row);
        prev_dp.swap(cur_dp);
    }
    for (int i = 0; i < k; ++i) {
        cout << ans[i] << '\n';
    }
    return 0;
}

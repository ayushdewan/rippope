#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    long long k;
    if (!(cin >> n >> k)) return 0;
    vector<long long> a(2 * n);
    for (int i = 0; i < n; ++i) {
        cin >> a[i];
        a[i + n] = a[i];
    }
    const int LOG = 18;
    int m = 2 * n;
    vector<vector<int>> up(LOG, vector<int>(m + 1, m));
    long long sum = 0;
    int r = 0;
    for (int l = 0; l < m; ++l) {
        while (r < m && r - l < n && sum + a[r] <= k) {
            sum += a[r++];
        }
        up[0][l] = r;
        sum -= a[l];
    }
    for (int j = 1; j < LOG; ++j) {
        for (int i = 0; i <= m; ++i) {
            up[j][i] = up[j - 1][up[j - 1][i]];
        }
    }
    int ans = n;
    for (int s = 0; s < n; ++s) {
        int cur = s, steps = 0;
        for (int j = LOG - 1; j >= 0; --j) {
            if (up[j][cur] < s + n) {
                cur = up[j][cur];
                steps += 1 << j;
            }
        }
        ans = min(ans, steps + 1);
    }
    cout << ans << '\n';
    return 0;
}

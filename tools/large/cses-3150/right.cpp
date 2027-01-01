#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    vector<int> x(n);
    for (int i = 0; i < n; ++i) cin >> x[i];
    vector<int> vals = x;
    sort(vals.begin(), vals.end());
    vals.erase(unique(vals.begin(), vals.end()), vals.end());
    vector<int> last(vals.size(), 0);
    long long ans = 0;
    for (int i = 1; i <= n; ++i) {
        int id = (int)(lower_bound(vals.begin(), vals.end(), x[i - 1]) - vals.begin());
        ans += 1LL * (i - last[id]) * (n - i + 1);
        last[id] = i;
    }
    cout << ans << '\n';
    return 0;
}

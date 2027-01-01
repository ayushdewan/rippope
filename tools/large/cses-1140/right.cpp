#include <bits/stdc++.h>
using namespace std;

struct Proj {
    int a, b;
    long long p;
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    vector<Proj> v(n);
    for (int i = 0; i < n; i++) cin >> v[i].a >> v[i].b >> v[i].p;
    sort(v.begin(), v.end(), [](const Proj& x, const Proj& y) {
        return x.b < y.b;
    });
    vector<int> ends(n);
    for (int i = 0; i < n; i++) ends[i] = v[i].b;
    vector<long long> dp(n + 1, 0);
    for (int i = 1; i <= n; i++) {
        int j = (int)(lower_bound(ends.begin(), ends.begin() + (i - 1), v[i - 1].a) - ends.begin());
        dp[i] = max(dp[i - 1], dp[j] + v[i - 1].p);
    }
    cout << dp[n] << '\n';
    return 0;
}

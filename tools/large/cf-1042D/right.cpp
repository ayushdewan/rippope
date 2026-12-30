#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; long long t; cin >> n >> t;
    vector<long long> p(n + 1);
    for (int i = 1; i <= n; i++) { cin >> p[i]; p[i] += p[i - 1]; }
    vector<long long> s = p; sort(s.begin(), s.end()); s.erase(unique(s.begin(), s.end()), s.end());
    int m = s.size(); vector<int> bit(m + 1);
    auto add = [&](int i) { for (; i <= m; i += i & -i) bit[i]++; };
    auto sum = [&](int i) { int r = 0; for (; i > 0; i -= i & -i) r += bit[i]; return r; };
    long long ans = 0;
    for (int r = 0; r <= n; r++) {
        // earlier prefix sums that are greater than p[r] - t
        ans += r - sum(upper_bound(s.begin(), s.end(), p[r] - t) - s.begin());
        add(lower_bound(s.begin(), s.end(), p[r]) - s.begin() + 1);
    }
    cout << ans << "\n";
}

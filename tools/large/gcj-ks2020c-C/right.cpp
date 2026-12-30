#include <bits/stdc++.h>
using namespace std;
typedef long long ll;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int t; cin >> t;
    for (int tc = 1; tc <= t; tc++) {
        int n; cin >> n;
        vector<int> p(n + 1); int low = 0, high = 0;
        for (int i = 1; i <= n; i++) { cin >> p[i]; p[i] += p[i - 1]; low = min(low, p[i]); high = max(high, p[i]); }
        vector<int> count(high - low + 1); ll ans = 0;  // count: earlier prefix sums
        count[-low] = 1; int least = 0;
        for (int i = 1; i <= n; i++) {
            least = min(least, p[i]);
            for (int s = 0; p[i] - s * s >= least; s++) ans += count[p[i] - s * s - low];
            count[p[i] - low]++;
        }
        cout << "Case #" << tc << ": " << ans << "\n";
    }
}

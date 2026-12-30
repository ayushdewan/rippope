#include <bits/stdc++.h>
using namespace std;
typedef long long ll;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int t; cin >> t;
    for (int tc = 1; tc <= t; tc++) {
        string s; int n; cin >> s >> n;
        ll ans = 0, run = 0, starts = 0;  // starts: how many first letters reach a run that ends here or before
        for (int i = 0; i < (int)s.size(); i++) {
            char c = s[i];
            run = c == 'a' || c == 'e' || c == 'i' || c == 'o' || c == 'u' ? 0 : run + 1;
            if (run >= n) starts = i - n + 2;
            ans += starts;
        }
        cout << "Case #" << tc << ": " << ans << "\n";
    }
}

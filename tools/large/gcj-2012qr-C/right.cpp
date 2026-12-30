#include <bits/stdc++.h>
using namespace std;
typedef long long ll;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int t; cin >> t;
    for (int tc = 1; tc <= t; tc++) {
        int a, b; cin >> a >> b;
        int top = 1; while (top * 10 <= a) top *= 10;
        ll ans = 0;
        for (int n = a; n <= b; n++)  // every turn of the digits, until n itself comes back
            for (int m = n / 10 + n % 10 * top; m != n; m = m / 10 + m % 10 * top)
                if (m > n && m <= b) ans++;
        cout << "Case #" << tc << ": " << ans << "\n";
    }
}

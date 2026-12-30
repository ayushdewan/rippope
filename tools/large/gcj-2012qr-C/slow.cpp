#include <bits/stdc++.h>
using namespace std;
typedef long long ll;
int top;
bool recycled(int n, int m) {
    for (int x = n / 10 + n % 10 * top; x != n; x = x / 10 + x % 10 * top) if (x == m) return true;
    return false;
}
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int t; cin >> t;
    for (int tc = 1; tc <= t; tc++) {
        int a, b; cin >> a >> b;
        top = 1; while (top * 10 <= a) top *= 10;
        ll ans = 0;
        for (int n = a; n <= b; n++) for (int m = n + 1; m <= b; m++) if (recycled(n, m)) ans++;
        cout << "Case #" << tc << ": " << ans << "\n";
    }
}

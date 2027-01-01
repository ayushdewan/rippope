#include <bits/stdc++.h>
using namespace std;
int main() {
    int n; long long x; cin >> n >> x;
    vector<long long> p(n + 1, 0);
    for (int i = 1; i <= n; ++i) { long long a; cin >> a; p[i] = p[i-1] + a; }
    long long ans = 0;
    for (int r = 1; r <= n; ++r) { long long v = p[r] - x, c = 0; for (int l = 0; l < r; ++l) c += p[l] == v; ans += c; }
    cout << ans << '\n';
}

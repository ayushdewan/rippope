#include <bits/stdc++.h>
using namespace std;
int main() {
    int n; cin >> n;
    vector<int> p(n + 1, 0);
    long long s = 0;
    for (int i = 1; i <= n; ++i) { long long x; cin >> x; s = ((s + x) % n + n) % n; p[i] = s; }
    long long ans = 0;
    for (int r = 1; r <= n; ++r) { int v = p[r], c = 0; for (int l = 0; l < r; ++l) c += p[l] == v; ans += c; }
    cout << ans << '\n';
}

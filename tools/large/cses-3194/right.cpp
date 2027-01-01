#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; cin >> n;
    int m = 1;
    while (m < n) m *= 2;
    vector<int> f(m);
    for (int i = 0; i < n; i++) cin >> f[i];
    for (int bit = 1; bit < m; bit *= 2)
        for (int mask = 0; mask < m; mask++)
            if (mask & bit) f[mask] ^= f[mask ^ bit];
    for (int i = 0; i < n; i++) cout << f[i] << (i + 1 < n ? " " : "\n");
}

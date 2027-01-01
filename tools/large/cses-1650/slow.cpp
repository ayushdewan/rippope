#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    if (!(cin >> n >> q)) return 0;
    vector<unsigned int> x(n + 1);
    for (int i = 1; i <= n; ++i) cin >> x[i];
    for (int i = 0; i < q; ++i) {
        int a, b;
        cin >> a >> b;
        unsigned int ans = 0;
        for (int j = a; j <= b; ++j) ans ^= x[j];
        cout << ans << '\n';
    }
    return 0;
}

#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    vector<int> p(n + 1, 0);
    for (int i = 1; i <= n; i++) {
        int x;
        cin >> x;
        p[i] = p[i - 1] ^ x;
    }
    int ans = 0;
    for (int r = 1; r <= n; r++)
        for (int l = 0; l < r; l++) ans = max(ans, p[r] ^ p[l]);
    cout << ans << '\n';
    return 0;
}

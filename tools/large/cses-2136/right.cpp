#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n, k;
    cin >> n >> k;
    vector<uint32_t> a(n);
    for (int i = 0; i < n; ++i) {
        string s;
        cin >> s;
        uint32_t mask = 0;
        for (char c : s) {
            mask = (mask << 1) | (uint32_t)(c - '0');
        }
        a[i] = mask;
    }

    sort(a.begin(), a.end());
    for (int i = 0; i + 1 < n; ++i) {
        if (a[i] == a[i + 1]) {
            cout << 0 << '\n';
            return 0;
        }
    }

    int ans = k;
    for (int i = 0; i < n; ++i) {
        uint32_t x = a[i];
        for (int j = i + 1; j < n; ++j) {
            int d = __builtin_popcount(x ^ a[j]);
            if (d < ans) ans = d;
        }
    }
    cout << ans << '\n';
    return 0;
}

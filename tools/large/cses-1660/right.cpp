#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n;
    long long x;
    cin >> n >> x;
    vector<long long> a(n);
    for (int i = 0; i < n; ++i) cin >> a[i];

    long long cur = 0, ans = 0;
    int l = 0;
    for (int r = 0; r < n; ++r) {
        cur += a[r];
        while (cur > x) {
            cur -= a[l++];
        }
        if (cur == x) ++ans;
    }
    cout << ans << '\n';
    return 0;
}

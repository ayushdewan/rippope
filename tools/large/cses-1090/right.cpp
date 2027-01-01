#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, x; cin >> n >> x;
    vector<int> p(n);
    for (int &v : p) cin >> v;
    sort(p.begin(), p.end());
    int l = 0, r = n - 1, ans = 0;
    while (l <= r) {
        if (l < r && p[l] + p[r] <= x) l++;
        r--;
        ans++;
    }
    cout << ans << "\n";
}

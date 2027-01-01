// From every start, walk right until a number comes again. The numbers are renamed first, so that a plain array can mark them.
#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; cin >> n;
    vector<int> a(n);
    for (int& x : a) cin >> x;
    vector<int> v = a;
    sort(v.begin(), v.end());
    for (int& x : a) x = lower_bound(v.begin(), v.end(), x) - v.begin();
    vector<int> seen(n, -1);
    long long ans = 0;
    for (int l = 0; l < n; l++) {
        for (int r = l; r < n && seen[a[r]] != l; r++) {
            seen[a[r]] = l;
            ans++;
        }
    }
    cout << ans << "\n";
}

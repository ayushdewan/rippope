#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    vector<int> a(n);
    for (int i = 0; i < n; i++) cin >> a[i];
    vector<int> vals = a;
    sort(vals.begin(), vals.end());
    vals.erase(unique(vals.begin(), vals.end()), vals.end());
    vector<int> last(vals.size(), -1);
    long long ans = 0;
    int l = 0;
    for (int r = 0; r < n; r++) {
        int id = int(lower_bound(vals.begin(), vals.end(), a[r]) - vals.begin());
        if (last[id] >= l) l = last[id] + 1;
        last[id] = r;
        ans += (r - l + 1);
    }
    cout << ans << '\n';
    return 0;
}

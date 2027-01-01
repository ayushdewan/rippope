#include <bits/stdc++.h>
using namespace std;
// Heaviest child first, with the heaviest partner that still fits and is not seated yet.
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, x; cin >> n >> x;
    vector<int> p(n);
    for (int &v : p) cin >> v;
    sort(p.begin(), p.end());
    vector<char> used(n, 0);
    int ans = 0;
    for (int i = n - 1; i >= 0; i--) {
        if (used[i]) continue;
        used[i] = 1;
        ans++;
        int j = min<int>(i, upper_bound(p.begin(), p.end(), x - p[i]) - p.begin()) - 1;
        while (j >= 0 && used[j]) j--;
        if (j >= 0) used[j] = 1;
    }
    cout << ans << "\n";
}

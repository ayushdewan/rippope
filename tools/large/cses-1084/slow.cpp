#include <bits/stdc++.h>
using namespace std;
// Each applicant, smallest wish first, jumps to the first size it accepts and walks on to a free apartment.
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, m, k; cin >> n >> m >> k;
    vector<long long> a(n), b(m);
    for (auto &v : a) cin >> v;
    for (auto &v : b) cin >> v;
    sort(a.begin(), a.end());
    sort(b.begin(), b.end());
    vector<char> used(m, 0);
    int ans = 0;
    for (int i = 0; i < n; i++) {
        int j = lower_bound(b.begin(), b.end(), a[i] - k) - b.begin();
        while (j < m && used[j]) j++;
        if (j < m && b[j] <= a[i] + k) { used[j] = 1; ans++; }
    }
    cout << ans << "\n";
}

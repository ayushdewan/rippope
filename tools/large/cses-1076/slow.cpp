#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, k;
    cin >> n >> k;
    vector<int> a(n), w;
    for (int& x : a) cin >> x;
    for (int i = 0; i < n; ++i) {
        if (i >= k) w.erase(lower_bound(w.begin(), w.end(), a[i - k]));
        w.insert(upper_bound(w.begin(), w.end(), a[i]), a[i]);
        if (i >= k - 1) cout << w[(k - 1) / 2] << ' ';
    }
    cout << '\n';
}

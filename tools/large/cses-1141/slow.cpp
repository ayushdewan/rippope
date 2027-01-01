#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; cin >> n;
    vector<int> a(n);
    for (auto& x : a) cin >> x;
    int left = 0, best = 0;
    for (int r = 0; r < n; r++) {
        for (int j = r - 1; j >= left; j--)
            if (a[j] == a[r]) { left = j + 1; break; }
        best = max(best, r - left + 1);
    }
    cout << best << "\n";
}

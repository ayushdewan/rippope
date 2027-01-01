#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    vector<int> a(n), b(n);
    for (int i = 0; i < n; ++i) cin >> a[i] >> b[i];
    int best = 0;
    for (int i = 0; i < n; ++i) {
        int t = a[i];
        int cnt = 0;
        for (int j = 0; j < n; ++j) {
            if (a[j] <= t && t <= b[j]) ++cnt;
        }
        best = max(best, cnt);
    }
    cout << best << '\n';
    return 0;
}

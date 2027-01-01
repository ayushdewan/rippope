#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, a, b;
    cin >> n >> a >> b;
    vector<long long> pref(n + 1, 0);
    for (int i = 1; i <= n; i++) { long long x; cin >> x; pref[i] = pref[i - 1] + x; }
    long long best = LLONG_MIN;
    int at = 0;
    for (int r = a; r <= n; r++) {
        int low = max(0, r - b), high = r - a;
        if (at < low) {
            at = low;
            for (int i = low + 1; i <= high; i++) if (pref[i] <= pref[at]) at = i;
        } else if (pref[high] <= pref[at]) at = high;
        best = max(best, pref[r] - pref[at]);
    }
    cout << best << "\n";
}

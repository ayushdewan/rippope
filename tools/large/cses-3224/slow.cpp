#include <bits/stdc++.h>
using namespace std;

// Counts kept in a map; the mode is looked for again only when the mode itself loses one.
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, k;
    cin >> n >> k;
    vector<int> a(n);
    for (int& x : a) cin >> x;
    map<int, int> freq;
    int best = 0, count = 0;
    bool stale = false;
    for (int i = 0; i < n; ++i) {
        int c = ++freq[a[i]];
        if (c > count || (c == count && a[i] < best)) best = a[i], count = c;
        if (i >= k) {
            int old = a[i - k];
            if (--freq[old] == 0) freq.erase(old);
            if (old == best) stale = true;
        }
        if (i >= k - 1) {
            if (stale) {
                count = 0;
                for (auto& [v, f] : freq)
                    if (f > count) best = v, count = f;
                stale = false;
            }
            cout << best << ' ';
        }
    }
    cout << '\n';
}

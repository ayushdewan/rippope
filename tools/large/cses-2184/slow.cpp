#include <bits/stdc++.h>
using namespace std;

// Sort the coins once; each query walks them from the smallest, taking those in its range.
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    cin >> n >> q;
    vector<pair<int, int>> c(n);
    for (int i = 0; i < n; i++) {
        cin >> c[i].first;
        c[i].second = i + 1;
    }
    sort(c.begin(), c.end());
    while (q--) {
        int a, b;
        cin >> a >> b;
        long long reach = 0;
        for (auto &[v, i] : c) {
            if (v > reach + 1) break;
            if (i >= a && i <= b) reach += v;
        }
        cout << reach + 1 << "\n";
    }
}

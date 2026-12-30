#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; cin >> n;
    vector<int> s(n), c(n);
    for (auto& x : s) cin >> x;
    for (auto& x : c) cin >> x;
    const int INF = 1e9;
    int best = INF;
    for (int j = 0; j < n; j++) {
        int l = INF, r = INF;
        for (int i = 0; i < j; i++) if (s[i] < s[j]) l = min(l, c[i]);
        for (int k = j + 1; k < n; k++) if (s[k] > s[j]) r = min(r, c[k]);
        if (l < INF && r < INF) best = min(best, l + c[j] + r);
    }
    cout << (best == INF ? -1 : best) << "\n";
}

#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, k, q; cin >> n >> k >> q;
    vector<int> cnt(200001);
    while (n--) { int l, r; cin >> l >> r; for (int t = l; t <= r; t++) cnt[t]++; }
    while (q--) {
        int a, b, res = 0; cin >> a >> b;
        for (int t = a; t <= b; t++) if (cnt[t] >= k) res++;
        cout << res << "\n";
    }
}

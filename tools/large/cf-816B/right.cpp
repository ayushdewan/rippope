#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    const int M = 200001;
    int n, k, q; cin >> n >> k >> q;
    vector<int> d(M + 1), good(M + 1);
    while (n--) { int l, r; cin >> l >> r; d[l]++; d[r + 1]--; }
    for (int t = 1; t < M; t++) { d[t] += d[t - 1]; good[t] = good[t - 1] + (d[t] >= k); }
    while (q--) { int a, b; cin >> a >> b; cout << good[b] - good[a - 1] << "\n"; }
}

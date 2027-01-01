#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, k; cin >> n >> k;
    vector<long long> x(n);
    long long lo = 0, hi = 0;
    for (auto &v : x) { cin >> v; lo = max(lo, v); hi += v; }
    while (lo < hi) {
        long long cap = lo + (hi - lo) / 2, cur = 0;
        int parts = 1;
        for (long long v : x) {
            if (cur + v > cap) { parts++; cur = 0; }
            cur += v;
        }
        if (parts <= k) hi = cap;
        else lo = cap + 1;
    }
    cout << lo << "\n";
}

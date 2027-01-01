#include <bits/stdc++.h>
using namespace std;
// Start at the lowest possible cap; while it needs too many parts, raise it to the smallest sum that would have changed a cut.
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, k; cin >> n >> k;
    vector<long long> x(n);
    long long mx = 0, total = 0;
    for (auto &v : x) { cin >> v; mx = max(mx, v); total += v; }
    long long cap = max(mx, (total + k - 1) / k);
    while (true) {
        long long cur = 0, next = LLONG_MAX;
        int parts = 1;
        for (long long v : x) {
            if (cur + v > cap) {
                next = min(next, cur + v);
                if (++parts > k) break;
                cur = v;
            } else cur += v;
        }
        if (parts <= k) break;
        cap = next;
    }
    cout << cap << "\n";
}

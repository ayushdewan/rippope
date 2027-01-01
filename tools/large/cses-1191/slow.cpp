#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    long long k;
    if (!(cin >> n >> k)) return 0;
    vector<long long> a(n);
    for (long long &x : a) cin >> x;
    int best = n;
    for (int s = 0; s < n; ++s) {
        int parts = 1;
        long long cur = 0;
        for (int step = 0; step < n; ++step) {
            long long v = a[(s + step) % n];
            if (cur + v <= k) {
                cur += v;
            } else {
                ++parts;
                cur = v;
            }
        }
        best = min(best, parts);
    }
    cout << best << '\n';
    return 0;
}

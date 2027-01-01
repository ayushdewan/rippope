#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    const int M = 1000000;
    int n;
    cin >> n;
    vector<int> cnt(M + 1, 0), mu(M + 1, 0);
    for (int i = 0; i < n; i++) { int x; cin >> x; cnt[x]++; }
    mu[1] = 1;
    long long ans = 0;
    for (int d = 1; d <= M; d++) {
        long long c = 0;
        for (int m = d; m <= M; m += d) {
            c += cnt[m];
            if (m > d) mu[m] -= mu[d];
        }
        ans += mu[d] * (c * (c - 1) / 2);
    }
    cout << ans << "\n";
}

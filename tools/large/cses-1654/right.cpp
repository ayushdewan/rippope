#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    const int B = 20;
    const int M = 1 << B;
    const int FULL = M - 1;
    vector<int> x(n), sub(M, 0), sup(M, 0);
    for (int i = 0; i < n; ++i) {
        cin >> x[i];
        ++sub[x[i]];
        ++sup[x[i]];
    }
    for (int b = 0; b < B; ++b) {
        int bit = 1 << b;
        for (int m = 0; m < M; ++m) {
            if (m & bit) sub[m] += sub[m ^ bit];
            else sup[m] += sup[m | bit];
        }
    }
    for (int i = 0; i < n; ++i) {
        int v = x[i];
        cout << sub[v] << ' ' << sup[v] << ' ' << (n - sub[FULL ^ v]) << '\n';
    }
    return 0;
}

#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    if (!(cin >> n >> q)) return 0;
    vector<long long> x(n + 1);
    for (int i = 1; i <= n; i++) cin >> x[i];
    while (q--) {
        int a, b;
        cin >> a >> b;
        long long cur = 0, best = 0;
        for (int i = a; i <= b; i++) {
            cur = max(0LL, cur + x[i]);
            best = max(best, cur);
        }
        cout << best << '\n';
    }
    return 0;
}

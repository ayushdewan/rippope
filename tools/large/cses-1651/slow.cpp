#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    if (!(cin >> n >> q)) return 0;
    vector<long long> x(n + 1);
    for (int i = 1; i <= n; ++i) cin >> x[i];
    while (q--) {
        int type;
        cin >> type;
        if (type == 1) {
            int a, b;
            long long u;
            cin >> a >> b >> u;
            for (int i = a; i <= b; ++i) x[i] += u;
        } else {
            int k;
            cin >> k;
            cout << x[k] << '\n';
        }
    }
    return 0;
}

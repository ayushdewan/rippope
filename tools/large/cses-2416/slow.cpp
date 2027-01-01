#include <bits/stdc++.h>
using namespace std;

// Walk over the subarray of each query, keeping the highest value so far.
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, q; cin >> n >> q;
    vector<int> x(n + 1);
    for (int i = 1; i <= n; i++) cin >> x[i];
    while (q--) {
        int a, b; cin >> a >> b;
        long long ops = 0;
        int high = 0;
        for (int i = a; i <= b; i++) {
            high = max(high, x[i]);
            ops += high - x[i];
        }
        cout << ops << "\n";
    }
}

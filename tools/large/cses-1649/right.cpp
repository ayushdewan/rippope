#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, q; cin >> n >> q;
    int size = 1;
    while (size < n) size *= 2;
    vector<int> low(2 * size, INT_MAX);
    for (int i = 0; i < n; i++) cin >> low[size + i];
    for (int i = size - 1; i > 0; i--) low[i] = min(low[2 * i], low[2 * i + 1]);
    while (q--) {
        int kind, a, b; cin >> kind >> a >> b;
        if (kind == 1) {
            int i = size + a - 1;
            low[i] = b;
            for (i /= 2; i > 0; i /= 2) low[i] = min(low[2 * i], low[2 * i + 1]);
        } else {
            int best = INT_MAX;
            for (int l = size + a - 1, r = size + b; l < r; l /= 2, r /= 2) {
                if (l & 1) best = min(best, low[l++]);
                if (r & 1) best = min(best, low[--r]);
            }
            cout << best << "\n";
        }
    }
}

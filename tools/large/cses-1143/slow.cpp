#include <bits/stdc++.h>
using namespace std;

// Direct O(n * m) linear scan simulation.
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m;
    if (!(cin >> n >> m)) return 0;
    vector<int> h(n);
    for (int i = 0; i < n; ++i) cin >> h[i];
    for (int j = 0; j < m; ++j) {
        int r;
        cin >> r;
        int chosen = 0;
        for (int i = 0; i < n; ++i) {
            if (h[i] >= r) {
                h[i] -= r;
                chosen = i + 1;
                break;
            }
        }
        if (j) cout << ' ';
        cout << chosen;
    }
    cout << '\n';
    return 0;
}

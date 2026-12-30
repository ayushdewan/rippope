#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; cin >> n;
    vector<int> a(n);
    for (auto& x : a) cin >> x;
    int q; cin >> q;
    while (q--) {
        int kind; cin >> kind;
        if (kind == 1) { int p, x; cin >> p >> x; a[p - 1] = x; }
        else {
            int x; cin >> x;
            for (int i = 0; i < n; i++) if (a[i] < x) a[i] = x;
        }
    }
    for (int x : a) cout << x << ' ';
    cout << "\n";
}

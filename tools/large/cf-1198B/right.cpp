#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; cin >> n;
    vector<int> a(n), when(n);
    for (auto& x : a) cin >> x;
    int q; cin >> q;
    vector<int> pay(q + 1);
    for (int i = 0; i < q; i++) {
        int kind; cin >> kind;
        if (kind == 1) { int p, x; cin >> p >> x; a[p - 1] = x; when[p - 1] = i; }
        else cin >> pay[i];
    }
    for (int i = q - 1; i >= 0; i--) pay[i] = max(pay[i], pay[i + 1]);
    for (int i = 0; i < n; i++) cout << max(a[i], pay[when[i]]) << ' ';
    cout << "\n";
}

#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, q; cin >> n >> q;
    vector<int> x(n);
    for (auto& v : x) cin >> v;
    while (q--) {
        int kind, a, b; cin >> kind >> a >> b;
        if (kind == 1) x[a - 1] = b;
        else cout << *min_element(x.begin() + a - 1, x.begin() + b) << '\n';
    }
}

#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, q; cin >> n >> q;
    vector<int> x(n);
    for (int& v : x) cin >> v;
    while (q--) {
        int a, b, c, d; cin >> a >> b >> c >> d;
        int count = 0;
        for (int i = a - 1; i < b; i++) if (x[i] >= c && x[i] <= d) count++;
        cout << count << "\n";
    }
}

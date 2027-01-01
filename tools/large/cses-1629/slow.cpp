#include <bits/stdc++.h>
using namespace std;
// Without sorting: each time, drop the movies that start too early and take the one of the rest that ends first.
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; cin >> n;
    vector<pair<int, int>> m(n);
    for (auto& [a, b] : m) cin >> a >> b;
    int last = 0, count = 0;
    while (true) {
        int end = INT_MAX, k = 0;
        for (auto [a, b] : m)
            if (a >= last) { m[k++] = {a, b}; end = min(end, b); }
        m.resize(k);
        if (!k) break;
        last = end; count++;
    }
    cout << count << "\n";
}

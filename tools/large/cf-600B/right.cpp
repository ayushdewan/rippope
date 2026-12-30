#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, m; cin >> n >> m;
    vector<int> a(n);
    for (auto& x : a) cin >> x;
    sort(a.begin(), a.end());
    while (m--) { int b; cin >> b; cout << upper_bound(a.begin(), a.end(), b) - a.begin() << ' '; }
    cout << "\n";
}

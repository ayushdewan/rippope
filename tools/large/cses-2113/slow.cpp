#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, m; cin >> n >> m;
    vector<int> a(n), b(m), ans(n + m - 1);
    for (int& x : a) cin >> x;
    for (int& x : b) cin >> x;
    for (int i = 0; i < n; i++)
        for (int j = 0; j < m; j++) ans[i + m - 1 - j] += a[i] * b[j];
    for (int v : ans) cout << v << ' ';
    cout << "\n";
}

#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, m; cin >> n >> m;
    if (n > m) { cout << 0 << "\n"; return 0; }
    vector<int> a(n);
    for (auto& x : a) cin >> x;
    long long res = 1 % m;
    for (int i = 0; i < n; i++)
        for (int j = i + 1; j < n; j++) res = res * abs(a[i] - a[j]) % m;
    cout << res << "\n";
}

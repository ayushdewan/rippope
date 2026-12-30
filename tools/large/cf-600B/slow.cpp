#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, m; cin >> n >> m;
    vector<int> a(n);
    for (auto& x : a) cin >> x;
    while (m--) {
        int b, cnt = 0; cin >> b;
        for (int i = 0; i < n; i++) if (a[i] <= b) cnt++;
        cout << cnt << ' ';
    }
    cout << "\n";
}

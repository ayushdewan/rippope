#include <bits/stdc++.h>
using namespace std;
typedef long long ll;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int t; cin >> t;
    for (int tc = 1; tc <= t; tc++) {
        int n; cin >> n;
        vector<int> v[2];
        for (int i = 0; i < n; i++) { int x; cin >> x; v[i % 2].push_back(x); }
        sort(v[0].begin(), v[0].end()); sort(v[1].begin(), v[1].end());
        int bad = -1;
        for (int i = 0; i + 1 < n && bad < 0; i++) if (v[i % 2][i / 2] > v[(i + 1) % 2][(i + 1) / 2]) bad = i;
        cout << "Case #" << tc << ": "; if (bad < 0) cout << "OK\n"; else cout << bad << "\n";
    }
}

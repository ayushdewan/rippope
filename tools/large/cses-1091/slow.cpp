#include <bits/stdc++.h>
using namespace std;
// The tickets sorted in a vector: binary search, then erase the sold one.
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, m; cin >> n >> m;
    vector<int> h(n);
    for (int &v : h) cin >> v;
    sort(h.begin(), h.end());
    for (int i = 0; i < m; i++) {
        int t; cin >> t;
        auto it = upper_bound(h.begin(), h.end(), t);
        if (it == h.begin()) cout << -1 << "\n";
        else {
            --it;
            cout << *it << "\n";
            h.erase(it);
        }
    }
}

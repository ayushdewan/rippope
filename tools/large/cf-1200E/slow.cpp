#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; string res, w; cin >> n >> res;
    while (--n) {
        cin >> w;
        for (int k = min(res.size(), w.size()); k >= 0; k--) {
            if (res.substr(res.size() - k) == w.substr(0, k)) { res += w.substr(k); break; }
        }
    }
    cout << res << "\n";
}

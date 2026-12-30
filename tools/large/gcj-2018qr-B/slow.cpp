#include <bits/stdc++.h>
using namespace std;
typedef long long ll;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int t; cin >> t;
    for (int tc = 1; tc <= t; tc++) {
        int n; cin >> n;
        vector<int> L(n); for (auto &x : L) cin >> x;
        for (bool done = false; !done;) {  // Trouble Sort as the statement gives it
            done = true;
            for (int i = 0; i < n - 2; i++) if (L[i] > L[i + 2]) { done = false; swap(L[i], L[i + 2]); }
        }
        int bad = -1;
        for (int i = 0; i + 1 < n && bad < 0; i++) if (L[i] > L[i + 1]) bad = i;
        cout << "Case #" << tc << ": "; if (bad < 0) cout << "OK\n"; else cout << bad << "\n";
    }
}

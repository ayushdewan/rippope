#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    string s;
    if (!(cin >> s)) return 0;
    int n = (int)s.size();
    bool first = true;
    for (int p = 1; p <= n; ++p) {
        bool ok = true;
        for (int i = p; i < n; ++i) {
            if (s[i] != s[i - p]) {
                ok = false;
                break;
            }
        }
        if (ok) {
            if (!first) cout << ' ';
            cout << p;
            first = false;
        }
    }
    cout << '\n';
    return 0;
}

#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    string s;
    if (!(cin >> s)) return 0;
    int n = (int)s.size();
    int best_l = 0, best_len = 1;
    for (int i = 0; i < n; ++i) {
        // odd length
        int l = i, r = i;
        while (l >= 0 && r < n && s[l] == s[r]) {
            if (r - l + 1 > best_len) {
                best_len = r - l + 1;
                best_l = l;
            }
            --l; ++r;
        }
        // even length
        l = i; r = i + 1;
        while (l >= 0 && r < n && s[l] == s[r]) {
            if (r - l + 1 > best_len) {
                best_len = r - l + 1;
                best_l = l;
            }
            --l; ++r;
        }
    }
    cout << s.substr(best_l, best_len) << '\n';
    return 0;
}

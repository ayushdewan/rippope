#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    string s;
    if (!(cin >> s)) return 0;
    int n = (int)s.size();
    int m;
    cin >> m;
    for (int i = 0; i < m; ++i) {
        int x;
        cin >> x;
        s[x - 1] = (s[x - 1] == '0' ? '1' : '0');
        int best = 1, cur = 1;
        for (int j = 1; j < n; ++j) {
            if (s[j] == s[j - 1]) cur++;
            else cur = 1;
            if (cur > best) best = cur;
        }
        if (i) cout << ' ';
        cout << best;
    }
    cout << '\n';
    return 0;
}

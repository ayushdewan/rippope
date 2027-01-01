#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    string s;
    if (!(cin >> s)) return 0;
    int n = (int)s.size();
    int best = 0;
    for (int i = 0; i < n; ++i) {
        int j = i;
        while (j < n && s[j] == s[i]) ++j;
        best = max(best, j - i);
    }
    cout << best << '\n';
    return 0;
}

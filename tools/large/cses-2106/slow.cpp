#include <bits/stdc++.h>
using namespace std;

// From every starting place, look further on for something one letter longer than the best so far.
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    string s;
    cin >> s;
    size_t n = s.size(), best = 0, at = 0;
    for (size_t i = 0; i < n; i++)
        while (i + best < n && s.find(s.substr(i, best + 1), i + 1) != string::npos) {
            best++;
            at = i;
        }
    if (best) cout << s.substr(at, best) << "\n";
    else cout << -1 << "\n";
}

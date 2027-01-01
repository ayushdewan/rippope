#include <bits/stdc++.h>
using namespace std;

// Direct std::string::find for each pattern (independent of Aho-Corasick).
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    string s;
    int k;
    if (!(cin >> s >> k)) return 0;
    for (int i = 0; i < k; ++i) {
        string p;
        cin >> p;
        size_t pos = s.find(p);
        if (pos == string::npos) cout << -1 << '\n';
        else cout << (pos + 1) << '\n';
    }
    return 0;
}

#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    string s;
    if (!(cin >> s)) return 0;
    int best = 1, cur = 1;
    for (size_t i = 1; i < s.size(); ++i) {
        if (s[i] == s[i - 1]) {
            ++cur;
        } else {
            cur = 1;
        }
        if (cur > best) best = cur;
    }
    cout << best << '\n';
    return 0;
}

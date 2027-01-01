// Compares letter by letter from every position for z; reads pi off the same matches.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    string s;
    cin >> s;
    int n = s.size();
    vector<int> z(n, 0), pi(n, 0);
    for (int i = 1; i < n; ++i) {
        int l = 0;
        while (i + l < n && s[l] == s[i + l]) ++l;
        z[i] = l;
    }
    // a match of length z[i] at i gives its end positions a border; the earliest start gives the longest
    for (int i = 1, done = 0; i < n; ++i)
        for (; done < i + z[i]; ++done)
            if (done >= i) pi[done] = done - i + 1;
    for (int i = 0; i < n; ++i) cout << (i ? " " : "") << z[i];
    cout << '\n';
    for (int i = 0; i < n; ++i) cout << (i ? " " : "") << pi[i];
    cout << '\n';
}

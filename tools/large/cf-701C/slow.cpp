#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; string s; cin >> n >> s;
    int kinds = set<char>(s.begin(), s.end()).size(), best = n;
    for (int l = 0; l < n; l++) {
        vector<bool> seen(128);
        int have = 0;
        for (int r = l; r < n; r++) {
            if (!seen[s[r]]) { seen[s[r]] = true; have++; }
            if (have == kinds) { best = min(best, r - l + 1); break; }
        }
    }
    cout << best << "\n";
}

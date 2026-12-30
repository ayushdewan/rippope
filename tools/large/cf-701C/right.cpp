#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; string s; cin >> n >> s;
    int kinds = set<char>(s.begin(), s.end()).size(), have = 0, best = n;
    vector<int> cnt(128);
    for (int l = 0, r = 0; r < n; r++) {
        if (cnt[s[r]]++ == 0) have++;
        while (have == kinds) {
            best = min(best, r - l + 1);
            if (--cnt[s[l++]] == 0) have--;
        }
    }
    cout << best << "\n";
}

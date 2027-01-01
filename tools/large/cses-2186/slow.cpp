#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    string s;
    if (!(cin >> s)) return 0;
    int n = (int)s.size();
    vector<int> present;
    bool seen[26] = {};
    for (char c : s) seen[c - 'a'] = true;
    for (int i = 0; i < 26; ++i) {
        if (seen[i]) present.push_back(i);
    }
    long long ans = 0;
    for (int l = 0; l < n; ++l) {
        int cnt[26] = {};
        for (int r = l; r < n; ++r) {
            cnt[s[r] - 'a']++;
            int target = cnt[present[0]];
            bool ok = true;
            for (int c : present) {
                if (cnt[c] != target) {
                    ok = false;
                    break;
                }
            }
            if (ok) ans++;
        }
    }
    cout << ans << '\n';
    return 0;
}

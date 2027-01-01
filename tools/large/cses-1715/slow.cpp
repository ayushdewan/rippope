#include <bits/stdc++.h>
using namespace std;

// Right: a product of binomials, each taken from Pascal's triangle kept one row at a time.
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    const int MOD = 1000000007;
    string s;
    cin >> s;
    int cnt[26] = {};
    for (char c : s) cnt[c - 'a']++;
    int n = s.size();
    vector<int> want(n + 1, -1);
    int total = 0;
    vector<pair<int, int>> need;
    for (int c = 0; c < 26; c++) {
        total += cnt[c];
        if (cnt[c]) need.push_back({total, cnt[c]});
    }
    vector<int> row(n + 1, 0);
    row[0] = 1;
    long long ans = 1;
    size_t at = 0;
    for (int i = 1; i <= n; i++) {
        for (int j = i; j > 0; j--) {
            row[j] += row[j - 1];
            if (row[j] >= MOD) row[j] -= MOD;
        }
        while (at < need.size() && need[at].first == i) ans = ans * row[need[at++].second] % MOD;
    }
    cout << ans << "\n";
}

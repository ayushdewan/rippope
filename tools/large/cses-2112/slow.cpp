#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    string s;
    if (!(cin >> s)) return 0;
    int n = (int)s.size();
    vector<int> ones;
    for (int i = 0; i < n; i++) {
        if (s[i] == '1') ones.push_back(i);
    }

    vector<int> cnt(n, 0);
    int m = (int)ones.size();
    for (int i = 0; i < m; i++) {
        for (int j = i + 1; j < m; j++) {
            cnt[ones[j] - ones[i]]++;
        }
    }

    for (int k = 1; k < n; k++) {
        if (k > 1) cout << ' ';
        cout << cnt[k];
    }
    cout << '\n';
    return 0;
}

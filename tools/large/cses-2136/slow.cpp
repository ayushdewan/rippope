#include <bits/stdc++.h>
using namespace std;

// Direct character-by-character comparison over all pairs of bit strings.
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n, k;
    cin >> n >> k;
    vector<string> s(n);
    for (int i = 0; i < n; ++i) cin >> s[i];

    int ans = k;
    for (int i = 0; i < n; ++i) {
        for (int j = i + 1; j < n; ++j) {
            int d = 0;
            for (int p = 0; p < k; ++p) {
                d += (s[i][p] != s[j][p]);
            }
            if (d < ans) ans = d;
        }
    }
    cout << ans << '\n';
    return 0;
}

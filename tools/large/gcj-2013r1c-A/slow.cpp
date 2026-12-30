#include <bits/stdc++.h>
using namespace std;
typedef long long ll;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int t; cin >> t;
    for (int tc = 1; tc <= t; tc++) {
        string s; int n; cin >> s >> n;
        int L = s.size(); ll ans = 0;
        for (int i = 0; i < L; i++) {  // every substring, by its first and last letter
            int run = 0; bool good = false;
            for (int j = i; j < L; j++) {
                char c = s[j];
                if (c == 'a' || c == 'e' || c == 'i' || c == 'o' || c == 'u') run = 0; else run++;
                if (run >= n) good = true;
                if (good) ans++;
            }
        }
        cout << "Case #" << tc << ": " << ans << "\n";
    }
}

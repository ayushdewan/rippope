#include <bits/stdc++.h>
using namespace std;
// Grows a palindrome around every middle and notes its length at the place where it ends.
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    string s; cin >> s;
    int n = s.size();
    vector<int> best(n, 1);
    for (int mid = 0; mid < 2 * n - 1; mid++) {
        int l = mid / 2, r = (mid + 1) / 2;
        while (l >= 0 && r < n && s[l] == s[r]) {
            best[r] = max(best[r], r - l + 1);
            l--; r++;
        }
    }
    for (int i = 0; i < n; i++) cout << best[i] << (i + 1 < n ? " " : "\n");
}

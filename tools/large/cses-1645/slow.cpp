#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    vector<int> a(n + 1);
    for (int i = 1; i <= n; i++) cin >> a[i];
    for (int i = 1; i <= n; i++) {
        int ans = 0;
        for (int j = i - 1; j >= 1; j--) {
            if (a[j] < a[i]) {
                ans = j;
                break;
            }
        }
        cout << ans << (i == n ? '\n' : ' ');
    }
    return 0;
}

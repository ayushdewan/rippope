#include <bits/stdc++.h>
using namespace std;

// Takes, place by place, the smallest number that is free and is not next to the one before, and steps back if none is.
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    vector<int> ans(n, 0);
    vector<char> used(n + 1, 0);
    int at = 0, from = 1;
    while (at >= 0 && at < n) {
        int x = from;
        while (x <= n && (used[x] || (at > 0 && abs(x - ans[at - 1]) == 1))) ++x;
        if (x <= n) {
            ans[at++] = x;
            used[x] = 1;
            from = 1;
        } else if (--at >= 0) {
            used[ans[at]] = 0;
            from = ans[at] + 1;
        }
    }
    if (at < 0) {
        cout << "NO SOLUTION\n";
        return 0;
    }
    for (int i = 0; i < n; ++i) cout << ans[i] << ' ';
    cout << '\n';
}

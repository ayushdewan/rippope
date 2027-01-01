#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    if (n == 2 || n == 3) {
        cout << "NO SOLUTION\n";
        return 0;
    }
    vector<int> ans;
    ans.reserve(n);
    int base = 0, rem = n;
    while (rem > 8) {
        ans.push_back(base + 1);
        ans.push_back(base + 3);
        ans.push_back(base + 5);
        ans.push_back(base + 2);
        ans.push_back(base + 4);
        base += 5;
        rem -= 5;
    }
    static const vector<vector<int>> tail = {
        {},
        {1},
        {},
        {},
        {2, 4, 1, 3},
        {1, 3, 5, 2, 4},
        {1, 3, 5, 2, 4, 6},
        {1, 3, 5, 2, 6, 4, 7},
        {1, 3, 5, 2, 6, 8, 4, 7}
    };
    for (int x : tail[rem]) ans.push_back(base + x);
    for (int i = 0; i < n; ++i) {
        if (i) cout << ' ';
        cout << ans[i];
    }
    cout << '\n';
    return 0;
}

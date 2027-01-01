#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n;
    if (!(cin >> n)) return 0;
    vector<int> row(n);
    for (int i = 0; i < n; ++i) cin >> row[i];
    for (int len = n; len > 1; --len) {
        for (int i = 0; i + 1 < len; ++i) {
            row[i] ^= row[i + 1];
        }
    }
    cout << row[0] << '\n';
    return 0;
}

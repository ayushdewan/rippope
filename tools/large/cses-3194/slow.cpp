#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; cin >> n;
    vector<int> row(n);
    for (int& x : row) cin >> x;
    for (int len = n; len > 0; len--) {
        cout << row[0] << (len > 1 ? " " : "\n");
        for (int j = 0; j + 1 < len; j++) row[j] ^= row[j + 1];
    }
}

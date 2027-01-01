#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, k; cin >> n >> k;
    vector<int> row(n);
    for (int& x : row) cin >> x;
    for (int len = n; len > k; len--)
        for (int j = 0; j + 1 < len; j++) row[j] ^= row[j + 1];
    for (int i = 0; i < k; i++) cout << row[i] << (i + 1 < k ? " " : "\n");
}

#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, q; cin >> n >> q;
    vector<vector<int>> low(1, vector<int>(n));
    for (auto& x : low[0]) cin >> x;
    for (int len = 2; len <= n; len *= 2) {
        const vector<int>& half = low.back();
        vector<int> row(n - len + 1);
        for (int i = 0; i + len <= n; i++) row[i] = min(half[i], half[i + len / 2]);
        low.push_back(move(row));
    }
    while (q--) {
        int a, b; cin >> a >> b;
        int k = bit_width(unsigned(b - a + 1)) - 1;
        cout << min(low[k][a - 1], low[k][b - (1 << k)]) << "\n";
    }
}

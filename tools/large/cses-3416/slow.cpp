#include <bits/stdc++.h>
using namespace std;

// For every pair of rows and every left column walk right until all letters are there.
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, k;
    cin >> n >> k;
    vector<string> g(n);
    for (auto& r : g) cin >> r;
    unsigned full = (1u << k) - 1;
    long long ans = 0;
    vector<unsigned> col(n);
    for (int top = 0; top < n; top++) {
        fill(col.begin(), col.end(), 0);
        for (int bottom = top; bottom < n; bottom++) {
            for (int c = 0; c < n; c++) col[c] |= 1u << (g[bottom][c] - 'A');
            for (int left = 0; left < n; left++) {
                unsigned have = 0;
                for (int right = left; right < n; right++) {
                    have |= col[right];
                    if (have == full) { ans += n - right; break; }
                }
            }
        }
    }
    cout << ans << "\n";
}

#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    const int dr[8] = {-2, -2, -1, -1, 1, 1, 2, 2};
    const int dc[8] = {-1, 1, -2, 2, -2, 2, -1, 1};
    for (long long k = 1; k <= n; ++k) {
        long long attacked = 0;
        for (int r = 0; r < k; ++r) {
            for (int c = 0; c < k; ++c) {
                for (int d = 0; d < 8; ++d) {
                    int nr = r + dr[d], nc = c + dc[d];
                    if (nr >= 0 && nr < k && nc >= 0 && nc < k) ++attacked;
                }
            }
        }
        long long total = (k * k) * (k * k - 1) / 2;
        cout << total - attacked / 2 << '\n';
    }
    return 0;
}

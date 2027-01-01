#include <bits/stdc++.h>
using namespace std;

// Independent witness: checks every subarray ending at i directly in O(n^2).
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n;
    if (!(cin >> n)) return 0;
    vector<long long> x(n + 1);
    for (int i = 1; i <= n; ++i) cin >> x[i];

    for (int i = 1; i <= n; ++i) {
        long long cur_sum = 0;
        long long best_sum = 0;
        int best_len = 1;
        for (int j = i; j >= 1; --j) {
            cur_sum += x[j];
            int cur_len = i - j + 1;
            if (j == i || cur_sum * best_len >= best_sum * cur_len) {
                best_sum = cur_sum;
                best_len = cur_len;
            }
        }
        if (i > 1) cout << ' ';
        cout << best_len;
    }
    cout << '\n';
    return 0;
}

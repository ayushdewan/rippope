#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    long long k;
    if (!(cin >> n >> k)) return 0;
    int lo = 1, hi = n;
    for (int i = 0; i < n; ++i) {
        long long rem = n - 1 - i;
        if (i) cout << ' ';
        if (k >= rem) {
            cout << hi--;
            k -= rem;
        } else {
            cout << lo++;
        }
    }
    cout << '\n';
    return 0;
}

#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    long long min_s = LLONG_MAX, max_s = LLONG_MIN;
    long long min_d = LLONG_MAX, max_d = LLONG_MIN;
    for (int i = 0; i < n; i++) {
        long long x, y;
        cin >> x >> y;
        long long s = x + y, d = x - y;
        min_s = min(min_s, s);
        max_s = max(max_s, s);
        min_d = min(min_d, d);
        max_d = max(max_d, d);
        cout << max(max_s - min_s, max_d - min_d) << '\n';
    }
    return 0;
}

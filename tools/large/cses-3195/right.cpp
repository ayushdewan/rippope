#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, k; cin >> n >> k;
    vector<int> a(n);
    for (int& x : a) cin >> x;
    int d = n - k, len = n;
    for (int step = 1; step <= d; step *= 2) {
        if (!(d & step)) continue;
        len -= step;
        for (int i = 0; i < len; i++) a[i] ^= a[i + step];
    }
    for (int i = 0; i < k; i++) cout << a[i] << (i + 1 < k ? " " : "\n");
}

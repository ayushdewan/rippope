#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    int maxv = 0;
    vector<int> a(n);
    for (int i = 0; i < n; ++i) {
        cin >> a[i];
        if (a[i] > maxv) maxv = a[i];
    }
    vector<int> cnt(maxv + 1, 0);
    for (int x : a) cnt[x]++;
    for (int g = maxv; g >= 1; --g) {
        int mults = 0;
        for (int m = g; m <= maxv; m += g) {
            mults += cnt[m];
            if (mults >= 2) {
                cout << g << '\n';
                return 0;
            }
        }
    }
    return 0;
}

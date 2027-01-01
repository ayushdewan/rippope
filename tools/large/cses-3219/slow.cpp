#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, k; cin >> n >> k;
    vector<int> a(n);
    for (int& x : a) cin >> x;
    vector<int> count(k + 2);
    int mex = 0;
    for (int i = 0; i < n; i++) {
        if (a[i] <= k) count[a[i]]++;
        if (i >= k && a[i - k] <= k && --count[a[i - k]] == 0 && a[i - k] < mex) mex = a[i - k];
        while (count[mex] > 0) mex++;
        if (i >= k - 1) cout << mex << (i + 1 < n ? " " : "\n");
    }
}

#include <bits/stdc++.h>
using namespace std;

// A sorted window in a vector. low and high are the sums of its h smallest and h largest numbers, h = k / 2.
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, k;
    cin >> n >> k;
    vector<int> a(n);
    for (int& x : a) cin >> x;
    vector<int> w(a.begin(), a.begin() + k);
    sort(w.begin(), w.end());
    int h = k / 2;
    long long low = 0, high = 0;
    for (int i = 0; i < h; ++i) low += w[i], high += w[k - 1 - i];
    cout << high - low;
    for (int i = k; i < n; ++i) {
        int p = lower_bound(w.begin(), w.end(), a[i - k]) - w.begin();
        if (p < h) low += w[h] - w[p];
        if (p >= k - h) high += w[k - h - 1] - w[p];
        w.erase(w.begin() + p);
        int v = a[i];
        int q = upper_bound(w.begin(), w.end(), v) - w.begin();
        if (q < h) low += v - w[h - 1];
        if (q >= k - h) high += v - w[k - 1 - h];
        w.insert(w.begin() + q, v);
        cout << ' ' << high - low;
    }
    cout << '\n';
}

#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, k;
    cin >> n >> k;
    vector<int> x(n);
    for (int& v : x) cin >> v;
    long long inv = 0;
    for (int i = 0; i < k; ++i)
        for (int j = 0; j < i; ++j) inv += x[j] > x[i];
    cout << inv;
    for (int i = k; i < n; ++i) {
        int old = x[i - k], cur = x[i], less = 0, more = 0;
        for (int j = i - k + 1; j < i; ++j) less += x[j] < old;
        for (int j = i - k + 1; j < i; ++j) more += x[j] > cur;
        inv += more - less;
        cout << ' ' << inv;
    }
    cout << '\n';
}

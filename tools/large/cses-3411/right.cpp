#include <bits/stdc++.h>
using namespace std;

static string to_str(__int128 v) {
    if (v == 0) return "0";
    bool neg = v < 0;
    if (neg) v = -v;
    string s;
    while (v > 0) {
        s.push_back(char('0' + (int)(v % 10)));
        v /= 10;
    }
    if (neg) s.push_back('-');
    reverse(s.begin(), s.end());
    return s;
}

static __int128 sum_1d(vector<long long>& a) {
    sort(a.begin(), a.end());
    __int128 total = 0;
    int n = (int)a.size();
    for (int i = 0; i < n; ++i) {
        total += (__int128)a[i] * (2LL * i - n + 1);
    }
    return total;
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    vector<long long> x(n), y(n);
    for (int i = 0; i < n; ++i) cin >> x[i] >> y[i];
    __int128 ans = sum_1d(x) + sum_1d(y);
    cout << to_str(ans) << '\n';
    return 0;
}

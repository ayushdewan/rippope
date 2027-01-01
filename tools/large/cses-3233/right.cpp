#include <bits/stdc++.h>
using namespace std;

static void fwht(vector<long long>& a, bool invert) {
    int n = (int)a.size();
    for (int len = 1; len < n; len <<= 1) {
        for (int i = 0; i < n; i += len << 1) {
            for (int j = 0; j < len; ++j) {
                long long u = a[i + j];
                long long v = a[i + j + len];
                a[i + j] = u + v;
                a[i + j + len] = u - v;
            }
        }
    }
    if (invert) {
        for (long long& x : a) x /= n;
    }
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    vector<int> p(n + 1, 0);
    int mx = 0;
    for (int i = 1; i <= n; ++i) {
        int x;
        cin >> x;
        p[i] = p[i - 1] ^ x;
        if (p[i] > mx) mx = p[i];
    }
    int M = 1;
    while (M <= mx) M <<= 1;

    vector<int> cnt(M, 0);
    bool has_zero = false;
    for (int v : p) {
        if (++cnt[v] >= 2) has_zero = true;
    }

    vector<long long> a(M, 0);
    for (int i = 0; i < M; ++i) {
        if (cnt[i] > 0) a[i] = 1;
    }
    fwht(a, false);
    for (int i = 0; i < M; ++i) a[i] *= a[i];
    fwht(a, true);

    vector<int> ans;
    if (has_zero) ans.push_back(0);
    for (int v = 1; v < M; ++v) {
        if (a[v] > 0) ans.push_back(v);
    }

    cout << ans.size() << '\n';
    for (size_t i = 0; i < ans.size(); ++i) {
        if (i) cout << ' ';
        cout << ans[i];
    }
    cout << '\n';
    return 0;
}

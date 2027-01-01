#include <bits/stdc++.h>
using namespace std;

struct BIT {
    int n;
    vector<int> f;
    explicit BIT(int n) : n(n), f(n + 1, 0) {}
    void add(int i, int d) {
        for (; i <= n; i += i & -i) f[i] += d;
    }
    int sum(int i) const {
        int s = 0;
        for (; i > 0; i -= i & -i) s += f[i];
        return s;
    }
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, k;
    if (!(cin >> n >> k)) return 0;
    vector<int> x(n);
    for (int i = 0; i < n; ++i) cin >> x[i];
    vector<int> vals = x;
    sort(vals.begin(), vals.end());
    vals.erase(unique(vals.begin(), vals.end()), vals.end());
    int m = (int)vals.size();
    vector<int> rk(n);
    for (int i = 0; i < n; ++i) {
        rk[i] = (int)(lower_bound(vals.begin(), vals.end(), x[i]) - vals.begin()) + 1;
    }

    BIT bit(m);
    long long inv = 0;
    for (int i = 0; i < k; ++i) {
        inv += i - bit.sum(rk[i]);
        bit.add(rk[i], 1);
    }
    cout << inv;
    for (int i = k; i < n; ++i) {
        int old_r = rk[i - k];
        bit.add(old_r, -1);
        inv -= bit.sum(old_r - 1);
        int cur_r = rk[i];
        inv += (k - 1) - bit.sum(cur_r);
        bit.add(cur_r, 1);
        cout << ' ' << inv;
    }
    cout << '\n';
    return 0;
}

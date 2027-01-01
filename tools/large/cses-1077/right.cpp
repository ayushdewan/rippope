#include <bits/stdc++.h>
using namespace std;

struct BIT {
    int n;
    vector<long long> t;
    BIT(int n) : n(n), t(n + 1, 0) {}
    void add(int i, long long delta) {
        for (; i <= n; i += i & -i) t[i] += delta;
    }
    long long sum(int i) const {
        long long s = 0;
        for (; i > 0; i -= i & -i) s += t[i];
        return s;
    }
    int kth(int k) const {
        int pos = 0;
        for (int pw = 1 << 18; pw > 0; pw >>= 1) {
            if (pos + pw <= n && t[pos + pw] < k) {
                pos += pw;
                k -= (int)t[pos];
            }
        }
        return pos + 1;
    }
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, k;
    if (!(cin >> n >> k)) return 0;
    vector<long long> a(n);
    for (long long &x : a) cin >> x;
    vector<long long> vals = a;
    sort(vals.begin(), vals.end());
    vals.erase(unique(vals.begin(), vals.end()), vals.end());
    int m = (int)vals.size();
    vector<int> id(n);
    for (int i = 0; i < n; ++i) {
        id[i] = (int)(lower_bound(vals.begin(), vals.end(), a[i]) - vals.begin()) + 1;
    }
    BIT cnt(m), tot(m);
    long long win_sum = 0;
    int half = (k + 1) / 2;
    for (int i = 0; i < n; ++i) {
        cnt.add(id[i], 1);
        tot.add(id[i], a[i]);
        win_sum += a[i];
        if (i >= k) {
            cnt.add(id[i - k], -1);
            tot.add(id[i - k], -a[i - k]);
            win_sum -= a[i - k];
        }
        if (i >= k - 1) {
            int p = cnt.kth(half);
            long long med = vals[p - 1];
            long long le_cnt = cnt.sum(p);
            long long le_sum = tot.sum(p);
            long long gt_cnt = k - le_cnt;
            long long gt_sum = win_sum - le_sum;
            long long cost = (med * le_cnt - le_sum) + (gt_sum - med * gt_cnt);
            if (i > k - 1) cout << ' ';
            cout << cost;
        }
    }
    cout << '\n';
    return 0;
}

#include <bits/stdc++.h>
using namespace std;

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

    vector<int> id(n);
    for (int i = 0; i < n; ++i) {
        id[i] = (int)(lower_bound(vals.begin(), vals.end(), x[i]) - vals.begin());
    }

    vector<int> cnt(vals.size(), 0);
    int distinct = 0;
    for (int i = 0; i < k; ++i) {
        if (cnt[id[i]]++ == 0) ++distinct;
    }

    cout << distinct;
    for (int i = k; i < n; ++i) {
        if (++cnt[id[i]] == 1) ++distinct;
        if (--cnt[id[i - k]] == 0) --distinct;
        cout << ' ' << distinct;
    }
    cout << '\n';
    return 0;
}

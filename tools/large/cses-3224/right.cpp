#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, k;
    if (!(cin >> n >> k)) return 0;
    vector<int> a(n);
    for (int &x : a) cin >> x;
    vector<int> vals = a;
    sort(vals.begin(), vals.end());
    vals.erase(unique(vals.begin(), vals.end()), vals.end());
    int m = (int)vals.size();
    vector<int> id(n);
    for (int i = 0; i < n; ++i) {
        id[i] = (int)(lower_bound(vals.begin(), vals.end(), a[i]) - vals.begin());
    }
    vector<int> cnt(m, 0);
    // Max-heap on (freq, -id): larger freq first, smaller id (smaller value) on tie
    priority_queue<pair<int, int>> pq;
    for (int i = 0; i < n; ++i) {
        int u = id[i];
        ++cnt[u];
        pq.push({cnt[u], -u});
        if (i >= k) {
            int v = id[i - k];
            --cnt[v];
            if (cnt[v] > 0) pq.push({cnt[v], -v});
        }
        if (i >= k - 1) {
            while (cnt[-pq.top().second] != pq.top().first) pq.pop();
            if (i > k - 1) cout << ' ';
            cout << vals[-pq.top().second];
        }
    }
    cout << '\n';
    return 0;
}

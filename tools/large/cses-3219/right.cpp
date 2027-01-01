#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, k;
    if (!(cin >> n >> k)) return 0;
    vector<int> a(n);
    for (int i = 0; i < n; i++) cin >> a[i];
    vector<int> cnt(k + 1, 0);
    for (int i = 0; i < k; i++) {
        if (a[i] <= k) cnt[a[i]]++;
    }
    priority_queue<int, vector<int>, greater<int>> missing;
    for (int v = 0; v <= k; v++) {
        if (cnt[v] == 0) missing.push(v);
    }
    vector<int> ans;
    ans.reserve(n - k + 1);
    ans.push_back(missing.top());
    for (int i = k; i < n; i++) {
        int out = a[i - k];
        int in = a[i];
        if (out <= k) {
            if (--cnt[out] == 0) missing.push(out);
        }
        if (in <= k) {
            cnt[in]++;
        }
        while (cnt[missing.top()] > 0) missing.pop();
        ans.push_back(missing.top());
    }
    for (size_t i = 0; i < ans.size(); i++) {
        if (i) cout << ' ';
        cout << ans[i];
    }
    cout << '\n';
    return 0;
}

#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    if (!(cin >> n >> q)) return 0;
    vector<int> t(n + 1);
    for (int i = 1; i <= n; ++i) cin >> t[i];
    vector<int> seen(n + 1, -1);
    vector<int> path;
    path.reserve(n + 1);
    for (int qi = 0; qi < q; ++qi) {
        int x;
        long long k;
        cin >> x >> k;
        path.clear();
        int cur = x;
        long long step = 0;
        while (step < k && seen[cur] == -1) {
            seen[cur] = (int)step;
            path.push_back(cur);
            cur = t[cur];
            ++step;
        }
        int ans = cur;
        if (step < k) {
            int cyc_start = seen[cur];
            int cyc_len = (int)step - cyc_start;
            long long rem = (k - step) % cyc_len;
            ans = path[cyc_start + (int)rem];
        }
        for (int v : path) seen[v] = -1;
        cout << ans << '\n';
    }
    return 0;
}

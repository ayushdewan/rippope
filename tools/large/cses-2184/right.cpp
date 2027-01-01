#include <bits/stdc++.h>
using namespace std;

// The coins with 2^k <= value < 2^(k+1): their places, running sums and a table of minima.
struct Group {
    vector<int> pos;
    vector<long long> pre{0};
    vector<vector<int>> low{{}};
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    cin >> n >> q;
    vector<Group> groups(30);
    for (int i = 1; i <= n; i++) {
        int x;
        cin >> x;
        Group &g = groups[31 - __builtin_clz(x)];
        g.pos.push_back(i);
        g.pre.push_back(g.pre.back() + x);
        g.low[0].push_back(x);
    }
    for (Group &g : groups) {
        int m = g.pos.size();
        for (int j = 1; (1 << j) <= m; j++) {
            g.low.emplace_back(m - (1 << j) + 1);
            for (int i = 0; i + (1 << j) <= m; i++)
                g.low[j][i] = min(g.low[j - 1][i], g.low[j - 1][i + (1 << (j - 1))]);
        }
    }
    while (q--) {
        int a, b;
        cin >> a >> b;
        long long reach = 0;
        for (const Group &g : groups) {
            int lo = lower_bound(g.pos.begin(), g.pos.end(), a) - g.pos.begin();
            int hi = upper_bound(g.pos.begin(), g.pos.end(), b) - g.pos.begin();
            if (lo == hi) continue;
            int j = 31 - __builtin_clz(hi - lo);
            if (min(g.low[j][lo], g.low[j][hi - (1 << j)]) > reach + 1) break;
            reach += g.pre[hi] - g.pre[lo];
        }
        cout << reach + 1 << "\n";
    }
}

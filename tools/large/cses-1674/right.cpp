#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n;
    cin >> n;
    vector<int> boss(n + 1, 0);
    vector<vector<int>> children(n + 1);
    for (int i = 2; i <= n; ++i) {
        cin >> boss[i];
        children[boss[i]].push_back(i);
    }

    vector<int> order;
    order.reserve(n);
    order.push_back(1);
    for (int idx = 0; idx < (int)order.size(); ++idx) {
        int u = order[idx];
        for (int v : children[u]) {
            order.push_back(v);
        }
    }

    vector<int> sub(n + 1, 0);
    for (int idx = n - 1; idx >= 1; --idx) {
        int u = order[idx];
        sub[boss[u]] += sub[u] + 1;
    }

    for (int i = 1; i <= n; ++i) {
        if (i > 1) cout << ' ';
        cout << sub[i];
    }
    cout << '\n';
    return 0;
}

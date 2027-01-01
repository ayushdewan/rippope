#include <bits/stdc++.h>
using namespace std;

// Direct step-by-step parent walking LCA (independent of binary lifting).
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n, q;
    if (!(cin >> n >> q)) return 0;

    vector<int> parent(n + 1, 1), depth(n + 1, 0);
    for (int i = 2; i <= n; i++) {
        cin >> parent[i];
        depth[i] = depth[parent[i]] + 1;
    }

    while (q--) {
        int a, b;
        cin >> a >> b;
        while (depth[a] > depth[b]) a = parent[a];
        while (depth[b] > depth[a]) b = parent[b];
        while (a != b) {
            a = parent[a];
            b = parent[b];
        }
        cout << a << '\n';
    }
    return 0;
}

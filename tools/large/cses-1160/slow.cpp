#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    if (!(cin >> n >> q)) return 0;
    vector<int> t(n + 1);
    for (int i = 1; i <= n; i++) cin >> t[i];
    vector<int> vis(n + 1, 0);
    for (int qi = 1; qi <= q; qi++) {
        int a, b;
        cin >> a >> b;
        int cur = a, steps = 0;
        while (cur != b && vis[cur] != qi) {
            vis[cur] = qi;
            cur = t[cur];
            steps++;
        }
        cout << (cur == b ? steps : -1) << '\n';
    }
    return 0;
}

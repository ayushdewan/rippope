#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    vector<array<int, 2>> nxt;
    nxt.reserve(31 * (n + 1));
    nxt.push_back({-1, -1});
    auto insert = [&](int val) {
        int u = 0;
        for (int b = 29; b >= 0; b--) {
            int bit = (val >> b) & 1;
            if (nxt[u][bit] == -1) {
                nxt[u][bit] = (int)nxt.size();
                nxt.push_back({-1, -1});
            }
            u = nxt[u][bit];
        }
    };
    auto query = [&](int val) {
        int u = 0, res = 0;
        for (int b = 29; b >= 0; b--) {
            int bit = (val >> b) & 1;
            if (nxt[u][bit ^ 1] != -1) {
                res |= (1 << b);
                u = nxt[u][bit ^ 1];
            } else {
                u = nxt[u][bit];
            }
        }
        return res;
    };
    insert(0);
    int pref = 0, ans = 0;
    for (int i = 0; i < n; i++) {
        int x;
        cin >> x;
        pref ^= x;
        ans = max(ans, query(pref));
        insert(pref);
    }
    cout << ans << '\n';
    return 0;
}

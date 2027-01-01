#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, q; cin >> n >> q;
    const int T = 1000000, INF = T + 1;
    vector<int> nxt(T + 2, INF);
    for (int i = 0; i < n; i++) { int a, b; cin >> a >> b; nxt[a] = min(nxt[a], b); }
    for (int t = T; t >= 1; t--) nxt[t] = min(nxt[t], nxt[t + 1]);
    while (q--) {
        int a, b; cin >> a >> b;
        int cur = a, ans = 0;
        while (nxt[cur] <= b) { cur = nxt[cur]; ans++; }
        cout << ans << "\n";
    }
}

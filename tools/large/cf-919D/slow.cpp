#include <bits/stdc++.h>
using namespace std;
int n, m, ans = 0;
string s;
vector<vector<int>> g;
vector<bool> onPath;
int cnt[26];
// walks every path; false if it runs into a cycle
bool dfs(int u) {
    if (onPath[u]) return false;
    onPath[u] = true;
    ans = max(ans, ++cnt[s[u] - 'a']);
    for (int v : g[u]) if (!dfs(v)) return false;
    cnt[s[u] - 'a']--;
    onPath[u] = false;
    return true;
}
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    cin >> n >> m >> s;
    g.resize(n); onPath.resize(n);
    while (m--) { int x, y; cin >> x >> y; g[x - 1].push_back(y - 1); }
    for (int i = 0; i < n; i++) if (!dfs(i)) { cout << -1 << "\n"; return 0; }
    cout << ans << "\n";
}

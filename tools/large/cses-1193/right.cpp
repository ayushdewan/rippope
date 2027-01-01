#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m;
    if (!(cin >> n >> m)) return 0;
    vector<string> g(n);
    int sr = -1, sc = -1, tr = -1, tc = -1;
    for (int i = 0; i < n; ++i) {
        cin >> g[i];
        for (int j = 0; j < m; ++j) {
            if (g[i][j] == 'A') { sr = i; sc = j; }
            if (g[i][j] == 'B') { tr = i; tc = j; }
        }
    }
    vector<int> dist(n * m, -1);
    vector<int> prev_dir(n * m, -1);
    queue<int> q;
    int start = sr * m + sc, target = tr * m + tc;
    dist[start] = 0;
    q.push(start);
    const int dr[4] = {0, 0, -1, 1};
    const int dc[4] = {-1, 1, 0, 0};
    const char ch[4] = {'L', 'R', 'U', 'D'};
    while (!q.empty()) {
        int u = q.front();
        q.pop();
        if (u == target) break;
        int r = u / m, c = u % m;
        for (int d = 0; d < 4; ++d) {
            int nr = r + dr[d], nc = c + dc[d];
            if (nr < 0 || nr >= n || nc < 0 || nc >= m) continue;
            if (g[nr][nc] == '#') continue;
            int v = nr * m + nc;
            if (dist[v] != -1) continue;
            dist[v] = dist[u] + 1;
            prev_dir[v] = d;
            q.push(v);
        }
    }
    if (dist[target] == -1) {
        cout << "NO\n";
        return 0;
    }
    string path;
    path.reserve(dist[target]);
    int cur = target;
    while (cur != start) {
        int d = prev_dir[cur];
        path.push_back(ch[d]);
        int r = cur / m - dr[d];
        int c = cur % m - dc[d];
        cur = r * m + c;
    }
    reverse(path.begin(), path.end());
    cout << "YES\n" << path.size() << '\n' << path << '\n';
    return 0;
}

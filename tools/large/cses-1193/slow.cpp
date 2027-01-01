#include <bits/stdc++.h>
using namespace std;

// A breadth-first search that keeps with every cell of the queue the whole path to it.
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m;
    cin >> n >> m;
    vector<string> g(n);
    int sr = 0, sc = 0;
    for (int i = 0; i < n; ++i) {
        cin >> g[i];
        for (int j = 0; j < m; ++j)
            if (g[i][j] == 'A') { sr = i; sc = j; }
    }
    queue<pair<int, string>> q;
    vector<char> seen(n * m, 0);
    q.push({sr * m + sc, ""});
    seen[sr * m + sc] = 1;
    const int dr[4] = {0, 0, -1, 1};
    const int dc[4] = {-1, 1, 0, 0};
    const char ch[4] = {'L', 'R', 'U', 'D'};
    while (!q.empty()) {
        int u = q.front().first;
        string path = q.front().second;
        q.pop();
        int r = u / m, c = u % m;
        if (g[r][c] == 'B') {
            cout << "YES\n" << path.size() << '\n' << path << '\n';
            return 0;
        }
        for (int d = 0; d < 4; ++d) {
            int nr = r + dr[d], nc = c + dc[d];
            if (nr < 0 || nr >= n || nc < 0 || nc >= m || g[nr][nc] == '#' || seen[nr * m + nc]) continue;
            seen[nr * m + nc] = 1;
            q.push({nr * m + nc, path + ch[d]});
        }
    }
    cout << "NO\n";
}

#include <bits/stdc++.h>
using namespace std;

static const int SHAPES[4][3][2] = {
    {{0, 0}, {0, 1}, {1, 0}},
    {{0, 0}, {0, 1}, {1, 1}},
    {{0, 0}, {1, 0}, {1, 1}},
    {{0, 0}, {1, 0}, {1, -1}}
};

int N, M;
vector<vector<int>> g;

bool bt(int pos, int tid) {
    while (pos < N * M && g[pos / M][pos % M] != -1) ++pos;
    if (pos == N * M) return true;
    int r = pos / M, c = pos % M;
    for (int s = 0; s < 4; ++s) {
        int r1 = r + SHAPES[s][1][0], c1 = c + SHAPES[s][1][1];
        int r2 = r + SHAPES[s][2][0], c2 = c + SHAPES[s][2][1];
        if (r1 < 0 || r1 >= N || c1 < 0 || c1 >= M || g[r1][c1] != -1) continue;
        if (r2 < 0 || r2 >= N || c2 < 0 || c2 >= M || g[r2][c2] != -1) continue;
        g[r][c] = g[r1][c1] = g[r2][c2] = tid;
        if (bt(pos + 1, tid + 1)) return true;
        g[r][c] = g[r1][c1] = g[r2][c2] = -1;
    }
    return false;
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int t;
    if (!(cin >> t)) return 0;
    while (t--) {
        cin >> N >> M;
        if ((N * M) % 3 != 0) {
            cout << "NO\n";
            continue;
        }
        g.assign(N, vector<int>(M, -1));
        if (!bt(0, 0)) {
            cout << "NO\n";
            continue;
        }
        int K = (N * M) / 3;
        vector<vector<int>> adj(K);
        for (int r = 0; r < N; ++r) {
            for (int c = 0; c < M; ++c) {
                int u = g[r][c];
                if (r + 1 < N && g[r + 1][c] != u) {
                    adj[u].push_back(g[r + 1][c]);
                    adj[g[r + 1][c]].push_back(u);
                }
                if (c + 1 < M && g[r][c + 1] != u) {
                    adj[u].push_back(g[r][c + 1]);
                    adj[g[r][c + 1]].push_back(u);
                }
            }
        }
        vector<int> col(K, -1);
        for (int u = 0; u < K; ++u) {
            unsigned int used = 0;
            for (int v : adj[u]) if (col[v] != -1) used |= (1u << col[v]);
            int c = 0;
            while (used & (1u << c)) ++c;
            col[u] = c;
        }
        cout << "YES\n";
        for (int r = 0; r < N; ++r) {
            for (int c = 0; c < M; ++c) cout << char('A' + col[g[r][c]]);
            cout << '\n';
        }
    }
    return 0;
}

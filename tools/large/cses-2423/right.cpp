#include <bits/stdc++.h>
using namespace std;

static const int PAT59[5][9] = {
    { 0,  0,  1,  1,  2,  2,  3,  3,  4},
    { 0,  5,  1,  6,  2,  7,  3,  4,  4},
    { 5,  5,  8,  6,  6,  7,  7,  9,  9},
    {10,  8,  8, 11, 12, 12, 13,  9, 14},
    {10, 10, 11, 11, 12, 13, 13, 14, 14}
};

static void fill_2x3(vector<vector<int>>& g, int r0, int c0, int rows, int cols, int& nxt) {
    for (int r = r0; r < r0 + rows; r += 2) {
        for (int c = c0; c < c0 + cols; c += 3) {
            int a = nxt++, b = nxt++;
            g[r][c] = a; g[r][c + 1] = a; g[r + 1][c] = a;
            g[r][c + 2] = b; g[r + 1][c + 1] = b; g[r + 1][c + 2] = b;
        }
    }
}

static void fill_3x2(vector<vector<int>>& g, int r0, int c0, int rows, int cols, int& nxt) {
    for (int r = r0; r < r0 + rows; r += 3) {
        for (int c = c0; c < c0 + cols; c += 2) {
            int a = nxt++, b = nxt++;
            g[r][c] = a; g[r][c + 1] = a; g[r + 1][c] = a;
            g[r + 1][c + 1] = b; g[r + 2][c] = b; g[r + 2][c + 1] = b;
        }
    }
}

static vector<string> color_grid(const vector<vector<int>>& tid) {
    int n = (int)tid.size(), m = (int)tid[0].size();
    int K = (n * m) / 3;
    vector<vector<int>> adj(K);
    for (int r = 0; r < n; ++r) {
        for (int c = 0; c < m; ++c) {
            int u = tid[r][c];
            if (r + 1 < n && tid[r + 1][c] != u) {
                int v = tid[r + 1][c];
                adj[u].push_back(v);
                adj[v].push_back(u);
            }
            if (c + 1 < m && tid[r][c + 1] != u) {
                int v = tid[r][c + 1];
                adj[u].push_back(v);
                adj[v].push_back(u);
            }
        }
    }
    vector<int> col(K, -1);
    for (int u = 0; u < K; ++u) {
        unsigned int used = 0;
        for (int v : adj[u]) {
            if (col[v] != -1) used |= (1u << col[v]);
        }
        int c = 0;
        while (used & (1u << c)) ++c;
        col[u] = c;
    }
    vector<string> out(n, string(m, 'A'));
    for (int r = 0; r < n; ++r)
        for (int c = 0; c < m; ++c)
            out[r][c] = char('A' + col[tid[r][c]]);
    return out;
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int t;
    if (!(cin >> t)) return 0;
    while (t--) {
        int n, m;
        cin >> n >> m;
        if ((n * m) % 3 != 0 || n == 1 || m == 1 || (n == 3 && m % 2 == 1) || (m == 3 && n % 2 == 1)) {
            cout << "NO\n";
            continue;
        }
        bool swapped = false;
        int R = n, C = m;
        if (C % 3 != 0) {
            swap(R, C);
            swapped = true;
        }
        vector<vector<int>> g(R, vector<int>(C, -1));
        int nxt = 0;
        if (R % 2 == 0) {
            fill_2x3(g, 0, 0, R, C, nxt);
        } else if (C % 2 == 0) {
            fill_3x2(g, 0, 0, 3, C, nxt);
            fill_2x3(g, 3, 0, R - 3, C, nxt);
        } else {
            // Both R and C are odd, C % 3 == 0, R >= 5, C >= 9
            int base = nxt;
            for (int r = 0; r < 5; ++r)
                for (int c = 0; c < 9; ++c)
                    g[r][c] = base + PAT59[r][c];
            nxt += 15;
            if (C > 9) {
                fill_3x2(g, 0, 9, 3, C - 9, nxt);
                fill_2x3(g, 3, 9, 2, C - 9, nxt);
            }
            if (R > 5) {
                fill_2x3(g, 5, 0, R - 5, C, nxt);
            }
        }
        vector<vector<int>> final_g(n, vector<int>(m));
        for (int r = 0; r < R; ++r) {
            for (int c = 0; c < C; ++c) {
                if (swapped) final_g[c][r] = g[r][c];
                else final_g[r][c] = g[r][c];
            }
        }
        auto res = color_grid(final_g);
        cout << "YES\n";
        for (const auto& row : res) cout << row << '\n';
    }
    return 0;
}

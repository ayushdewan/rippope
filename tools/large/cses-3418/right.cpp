#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, k;
    cin >> n >> k;
    vector<string> g(n);
    for (auto& s : g) cin >> s;
    vector<vector<int>> down(n, vector<int>(n, 1));
    for (int i = n - 2; i >= 0; i--)
        for (int j = 0; j < n; j++)
            if (g[i][j] == g[i + 1][j]) down[i][j] = down[i + 1][j] + 1;
    vector<long long> res(26, 0);
    for (int a = 0; a < n; a++)
        for (int b = a; b < n; b++) {
            int h = b - a + 1;
            char run = 0;
            long long sides = 0;
            for (int j = 0; j < n; j++) {
                char c = g[a][j] == g[b][j] ? g[a][j] : 0;
                if (c != run) run = c, sides = 0;
                if (c && down[a][j] >= h) res[c - 'A'] += ++sides;
            }
        }
    for (int i = 0; i < k; i++) cout << res[i] << "\n";
}

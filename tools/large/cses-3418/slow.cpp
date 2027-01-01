#include <bits/stdc++.h>
using namespace std;

// For every upper left corner and every lower row walk right while the top and the bottom hold the letter.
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
        for (int l = 0; l < n; l++) {
            char c = g[a][l];
            for (int b = a; b < a + down[a][l]; b++) {
                int h = b - a + 1;
                for (int r = l; r < n && g[a][r] == c && g[b][r] == c; r++)
                    if (down[a][r] >= h) res[c - 'A']++;
            }
        }
    for (int i = 0; i < k; i++) cout << res[i] << "\n";
}

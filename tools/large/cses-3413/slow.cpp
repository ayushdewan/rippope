// For every upper left corner grow the square while prefix sums say it is all one letter.
#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, k;
    cin >> n >> k;
    vector<string> g(n);
    for (auto& r : g) cin >> r;
    vector<long long> t(26);
    vector<vector<int>> p(n + 1, vector<int>(n + 1));
    for (int x = 0; x < k; x++) {
        for (int i = 0; i < n; i++)
            for (int j = 0; j < n; j++) p[i + 1][j + 1] = p[i][j + 1] + p[i + 1][j] - p[i][j] + (g[i][j] == 'A' + x);
        for (int i = 0; i < n; i++)
            for (int j = 0; j < n; j++) {
                if (g[i][j] != 'A' + x) continue;
                for (int s = 1; i + s <= n && j + s <= n; s++) {
                    if (p[i + s][j + s] - p[i][j + s] - p[i + s][j] + p[i][j] != s * s) break;
                    t[x]++;
                }
            }
    }
    for (int c = 0; c < k; c++) cout << t[c] << "\n";
}

#include <bits/stdc++.h>
using namespace std;

// For every lower right corner go up row by row, keeping the shortest run of the letter to the left.
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, k;
    cin >> n >> k;
    vector<string> g(n);
    for (auto& r : g) cin >> r;
    vector<vector<int>> run(n, vector<int>(n, 1));
    vector<long long> total(26);
    for (int i = 0; i < n; i++)
        for (int j = 0; j < n; j++) {
            if (j && g[i][j] == g[i][j - 1]) run[i][j] = run[i][j - 1] + 1;
            int w = n;
            long long s = 0;
            for (int t = i; t >= 0 && g[t][j] == g[i][j]; t--) {
                w = min(w, run[t][j]);
                s += w;
            }
            total[g[i][j] - 'A'] += s;
        }
    for (int c = 0; c < k; c++) cout << total[c] << "\n";
}

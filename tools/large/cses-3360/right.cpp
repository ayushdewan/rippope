#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, k;
    cin >> n >> k;
    vector<string> g(n);
    for (auto& row : g) cin >> row;

    // seen[a][b]: the last letter that had both columns a and b in one row
    vector<char> seen((size_t)n * n, 0);
    vector<int> cols;
    for (char letter = 'A'; letter < 'A' + k; letter++) {
        bool found = false;
        for (int r = 0; r < n && !found; r++) {
            cols.clear();
            for (int j = 0; j < n; j++)
                if (g[r][j] == letter) cols.push_back(j);
            for (size_t i = 0; i < cols.size() && !found; i++)
                for (size_t j = i + 1; j < cols.size(); j++) {
                    char& cell = seen[(size_t)cols[i] * n + cols[j]];
                    if (cell == letter) {
                        found = true;
                        break;
                    }
                    cell = letter;
                }
        }
        cout << (found ? "YES" : "NO") << "\n";
    }
}

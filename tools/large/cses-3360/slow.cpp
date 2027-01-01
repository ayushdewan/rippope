#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, k; cin >> n >> k;
    vector<string> g(n);
    for (auto& row : g) cin >> row;
    for (char letter = 'A'; letter < 'A' + k; letter++) {
        bool found = false;
        for (int a = 0; a < n && !found; a++)
            for (int b = a + 1; b < n && !found; b++) {
                int common = 0;
                for (int c = 0; c < n; c++)
                    if (g[a][c] == letter && g[b][c] == letter && ++common == 2) {
                        found = true;
                        break;
                    }
            }
        cout << (found ? "YES" : "NO") << "\n";
    }
}

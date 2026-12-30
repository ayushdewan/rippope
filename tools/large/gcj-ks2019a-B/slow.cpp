#include <bits/stdc++.h>
using namespace std;
typedef long long ll;
int R, C; vector<string> g;
int farthest() {  // breadth first from all offices
    vector<int> dist(R * C, -1), q; int far = 0;
    for (int i = 0; i < R * C; i++) if (g[i / C][i % C] == '1') { dist[i] = 0; q.push_back(i); }
    for (size_t h = 0; h < q.size(); h++) {
        int r = q[h] / C, c = q[h] % C, d = dist[q[h]] + 1; far = d - 1;
        auto go = [&](int r, int c) { if (r >= 0 && r < R && c >= 0 && c < C && dist[r * C + c] < 0) { dist[r * C + c] = d; q.push_back(r * C + c); } };
        go(r - 1, c); go(r + 1, c); go(r, c - 1); go(r, c + 1);
    }
    return far;
}
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int t; cin >> t;
    for (int tc = 1; tc <= t; tc++) {
        cin >> R >> C; g.resize(R); for (auto &x : g) cin >> x;
        int best = farthest();
        for (int r = 0; r < R; r++) for (int c = 0; c < C; c++) if (g[r][c] == '0') { g[r][c] = '1'; best = min(best, farthest()); g[r][c] = '0'; }  // tries every place
        cout << "Case #" << tc << ": " << best << "\n";
    }
}

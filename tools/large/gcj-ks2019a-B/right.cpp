#include <bits/stdc++.h>
using namespace std;
typedef long long ll;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int t; cin >> t;
    for (int tc = 1; tc <= t; tc++) {
        int R, C; cin >> R >> C;
        vector<string> g(R); for (auto &x : g) cin >> x;
        vector<int> dist(R * C, -1), q;
        for (int i = 0; i < R * C; i++) if (g[i / C][i % C] == '1') { dist[i] = 0; q.push_back(i); }
        for (size_t h = 0; h < q.size(); h++) {
            int r = q[h] / C, c = q[h] % C, d = dist[q[h]] + 1;
            auto go = [&](int r, int c) { if (r >= 0 && r < R && c >= 0 && c < C && dist[r * C + c] < 0) { dist[r * C + c] = d; q.push_back(r * C + c); } };
            go(r - 1, c); go(r + 1, c); go(r, c - 1); go(r, c + 1);
        }
        auto fits = [&](int K) {  // is there a square within K of all squares that are farther than K from an office?
            int hs = -1e9, ls = 1e9, hd = -1e9, ld = 1e9;
            for (int r = 0; r < R; r++) for (int c = 0; c < C; c++) if (dist[r * C + c] > K) { hs = max(hs, r + c); ls = min(ls, r + c); hd = max(hd, r - c); ld = min(ld, r - c); }
            if (hs < 0) return true;
            for (int r = 0; r < R; r++) for (int c = 0; c < C; c++) if (max({hs - r - c, r + c - ls, hd - r + c, r - c - ld}) <= K) return true;
            return false;
        };
        int lo = 0, hi = R + C;
        while (lo < hi) { int mid = (lo + hi) / 2; if (fits(mid)) hi = mid; else lo = mid + 1; }
        cout << "Case #" << tc << ": " << lo << "\n";
    }
}

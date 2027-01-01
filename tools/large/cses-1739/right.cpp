#include <bits/stdc++.h>
using namespace std;

static int bit[1005][1005];
static uint8_t grid[1005][1005];
static int n;

inline void add(int y, int x, int delta) {
    for (int i = y; i <= n; i += i & -i) {
        int* row = bit[i];
        for (int j = x; j <= n; j += j & -j) {
            row[j] += delta;
        }
    }
}

inline int pref(int y, int x) {
    int s = 0;
    for (int i = y; i > 0; i -= i & -i) {
        const int* row = bit[i];
        for (int j = x; j > 0; j -= j & -j) {
            s += row[j];
        }
    }
    return s;
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int q;
    if (!(cin >> n >> q)) return 0;

    for (int i = 1; i <= n; ++i) {
        string s;
        cin >> s;
        for (int j = 1; j <= n; ++j) {
            if (s[j - 1] == '*') {
                grid[i][j] = 1;
                bit[i][j] = 1;
            }
        }
    }

    for (int i = 1; i <= n; ++i) {
        for (int j = 1; j <= n; ++j) {
            int nj = j + (j & -j);
            if (nj <= n) bit[i][nj] += bit[i][j];
        }
    }
    for (int i = 1; i <= n; ++i) {
        int ni = i + (i & -i);
        if (ni <= n) {
            for (int j = 1; j <= n; ++j) {
                bit[ni][j] += bit[i][j];
            }
        }
    }

    string out;
    out.reserve(q * 4);
    for (int k = 0; k < q; ++k) {
        int type;
        cin >> type;
        if (type == 1) {
            int y, x;
            cin >> y >> x;
            int delta = grid[y][x] ? -1 : 1;
            grid[y][x] ^= 1;
            add(y, x, delta);
        } else {
            int y1, x1, y2, x2;
            cin >> y1 >> x1 >> y2 >> x2;
            int ans = pref(y2, x2) - pref(y1 - 1, x2) - pref(y2, x1 - 1) + pref(y1 - 1, x1 - 1);
            out += to_string(ans);
            out += '\n';
        }
    }
    cout << out;
    return 0;
}

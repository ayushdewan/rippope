#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    string s;
    if (!(cin >> s)) return 0;
    int n = (int)s.size();

    // Palindromic tree (Eertree):
    // node 0: even root (len = 0, link = 1)
    // node 1: odd root (len = -1, link = 1)
    vector<array<int, 26>> nxt(n + 3);
    vector<int> len(n + 3, 0), link(n + 3, 0);
    len[0] = 0;
    link[0] = 1;
    len[1] = -1;
    link[1] = 1;
    int sz = 2, last = 0;

    vector<int> ans(n);
    for (int i = 0; i < n; ++i) {
        int c = s[i] - 'a';
        int cur = last;
        while (i - 1 - len[cur] < 0 || s[i - 1 - len[cur]] != s[i]) {
            cur = link[cur];
        }
        if (!nxt[cur][c]) {
            int now = sz++;
            len[now] = len[cur] + 2;
            if (cur == 1) {
                link[now] = 0;
            } else {
                int tmp = link[cur];
                while (i - 1 - len[tmp] < 0 || s[i - 1 - len[tmp]] != s[i]) {
                    tmp = link[tmp];
                }
                link[now] = nxt[tmp][c];
            }
            nxt[cur][c] = now;
        }
        last = nxt[cur][c];
        ans[i] = len[last];
    }

    for (int i = 0; i < n; ++i) {
        if (i) cout << ' ';
        cout << ans[i];
    }
    cout << '\n';
    return 0;
}

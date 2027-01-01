#include <bits/stdc++.h>
using namespace std;

struct State {
    int len = 0, link = -1;
    array<int, 26> next{};  // 0 means no edge: no edge ever leads back to the start
};

int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    string s;
    int k;
    cin >> s >> k;
    int n = s.size();
    vector<State> st(2 * n + 1);
    vector<int> occ(2 * n + 1, 0);
    int sz = 1, last = 0;
    for (char ch : s) {
        int c = ch - 'a';
        int cur = sz++;
        st[cur].len = st[last].len + 1;
        occ[cur] = 1;
        int p = last;
        while (p != -1 && !st[p].next[c]) {
            st[p].next[c] = cur;
            p = st[p].link;
        }
        if (p == -1) {
            st[cur].link = 0;
        } else {
            int q = st[p].next[c];
            if (st[p].len + 1 == st[q].len) {
                st[cur].link = q;
            } else {
                int clone = sz++;
                st[clone] = st[q];
                st[clone].len = st[p].len + 1;
                while (p != -1 && st[p].next[c] == q) {
                    st[p].next[c] = clone;
                    p = st[p].link;
                }
                st[q].link = st[cur].link = clone;
            }
        }
        last = cur;
    }
    vector<int> cnt(n + 1, 0), order(sz);
    for (int i = 0; i < sz; i++) cnt[st[i].len]++;
    for (int i = 1; i <= n; i++) cnt[i] += cnt[i - 1];
    for (int i = sz - 1; i >= 0; i--) order[--cnt[st[i].len]] = i;
    for (int i = sz - 1; i >= 1; i--) occ[st[order[i]].link] += occ[order[i]];
    while (k--) {
        string p;
        cin >> p;
        int u = 0;
        for (char ch : p) {
            u = st[u].next[ch - 'a'];
            if (!u) break;
        }
        cout << (u ? occ[u] : 0) << "\n";
    }
}

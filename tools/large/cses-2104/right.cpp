#include <bits/stdc++.h>
using namespace std;

struct Node {
    int nxt[26];
    int fail;
    Node() : fail(0) { memset(nxt, 0, sizeof(nxt)); }
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    string s;
    int k;
    if (!(cin >> s >> k)) return 0;

    vector<Node> tr;
    tr.reserve(500005);
    tr.emplace_back();

    vector<int> end_node(k), pat_len(k);
    for (int i = 0; i < k; ++i) {
        string p;
        cin >> p;
        pat_len[i] = (int)p.size();
        int u = 0;
        for (char ch : p) {
            int c = ch - 'a';
            if (!tr[u].nxt[c]) {
                tr[u].nxt[c] = (int)tr.size();
                tr.emplace_back();
            }
            u = tr[u].nxt[c];
        }
        end_node[i] = u;
    }

    int sz = (int)tr.size();
    vector<int> order;
    order.reserve(sz);
    queue<int> q;
    for (int c = 0; c < 26; ++c) {
        if (tr[0].nxt[c]) {
            q.push(tr[0].nxt[c]);
        }
    }
    while (!q.empty()) {
        int u = q.front();
        q.pop();
        order.push_back(u);
        int f = tr[u].fail;
        for (int c = 0; c < 26; ++c) {
            int v = tr[u].nxt[c];
            if (v) {
                tr[v].fail = tr[f].nxt[c];
                q.push(v);
            } else {
                tr[u].nxt[c] = tr[f].nxt[c];
            }
        }
    }

    const int INF = 1e9;
    vector<int> first_end(sz, INF);
    int u = 0;
    for (int i = 0; i < (int)s.size(); ++i) {
        u = tr[u].nxt[s[i] - 'a'];
        if (first_end[u] == INF) first_end[u] = i + 1;
    }

    for (int i = (int)order.size() - 1; i >= 0; --i) {
        int node = order[i];
        int f = tr[node].fail;
        if (first_end[node] < first_end[f]) first_end[f] = first_end[node];
    }

    for (int i = 0; i < k; ++i) {
        int e = first_end[end_node[i]];
        if (e == INF) cout << -1 << '\n';
        else cout << (e - pat_len[i] + 1) << '\n';
    }
    return 0;
}

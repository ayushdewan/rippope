#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n, m, q;
    cin >> n >> m >> q;
    vector<vector<int>> adj(n + 1);
    for (int i = 0; i < m; ++i) {
        int a, b;
        cin >> a >> b;
        adj[a].push_back(b);
    }

    // Iterative Tarjan's SCC algorithm
    vector<int> tin(n + 1, 0), low(n + 1, 0), comp(n + 1, -1);
    vector<char> on_st(n + 1, 0);
    vector<int> tarjan_st;
    tarjan_st.reserve(n);
    int timer = 0, comp_cnt = 0;

    struct Frame { int u, idx; };
    vector<Frame> call_st;
    call_st.reserve(n);

    for (int start = 1; start <= n; ++start) {
        if (tin[start]) continue;
        tin[start] = low[start] = ++timer;
        tarjan_st.push_back(start);
        on_st[start] = 1;
        call_st.push_back({start, 0});

        while (!call_st.empty()) {
            Frame& cur = call_st.back();
            int u = cur.u;
            if (cur.idx < (int)adj[u].size()) {
                int v = adj[u][cur.idx++];
                if (!tin[v]) {
                    tin[v] = low[v] = ++timer;
                    tarjan_st.push_back(v);
                    on_st[v] = 1;
                    call_st.push_back({v, 0});
                } else if (on_st[v]) {
                    if (tin[v] < low[u]) low[u] = tin[v];
                }
            } else {
                call_st.pop_back();
                if (!call_st.empty()) {
                    int p = call_st.back().u;
                    if (low[u] < low[p]) low[p] = low[u];
                }
                if (low[u] == tin[u]) {
                    while (true) {
                        int x = tarjan_st.back();
                        tarjan_st.pop_back();
                        on_st[x] = 0;
                        comp[x] = comp_cnt;
                        if (x == u) break;
                    }
                    ++comp_cnt;
                }
            }
        }
    }

    // Build condensed DAG (Tarjan comp IDs are already in reverse topological order:
    // every edge c -> d satisfies c > d)
    vector<vector<int>> dag(comp_cnt);
    for (int u = 1; u <= n; ++u) {
        int cu = comp[u];
        for (int v : adj[u]) {
            int cv = comp[v];
            if (cu != cv) dag[cu].push_back(cv);
        }
    }
    for (int c = 0; c < comp_cnt; ++c) {
        if (dag[c].size() > 1) {
            sort(dag[c].begin(), dag[c].end());
            dag[c].erase(unique(dag[c].begin(), dag[c].end()), dag[c].end());
        }
    }

    static constexpr int WORDS = 8;
    static constexpr int BLOCK = WORDS * 64; // 512 target SCCs per pass
    int num_blocks = (comp_cnt + BLOCK - 1) / BLOCK;

    struct Query { int ca, bit, id; };
    vector<vector<Query>> by_block(num_blocks);
    for (int i = 0; i < q; ++i) {
        int a, b;
        cin >> a >> b;
        int ca = comp[a], cb = comp[b];
        by_block[cb / BLOCK].push_back({ca, cb % BLOCK, i});
    }

    vector<char> ans(q, 0);
    vector<array<uint64_t, WORDS>> dp(comp_cnt);

    for (int blk = 0; blk < num_blocks; ++blk) {
        if (by_block[blk].empty()) continue;
        int lo = blk * BLOCK;
        int hi = min(comp_cnt, lo + BLOCK);
        for (int c = 0; c < comp_cnt; ++c) {
            dp[c].fill(0);
            if (c >= lo && c < hi) {
                int bit = c - lo;
                dp[c][bit >> 6] |= (1ULL << (bit & 63));
            }
            for (int d : dag[c]) {
                for (int w = 0; w < WORDS; ++w) {
                    dp[c][w] |= dp[d][w];
                }
            }
        }
        for (const auto& qr : by_block[blk]) {
            if ((dp[qr.ca][qr.bit >> 6] >> (qr.bit & 63)) & 1ULL) {
                ans[qr.id] = 1;
            }
        }
    }

    for (int i = 0; i < q; ++i) {
        cout << (ans[i] ? "YES\n" : "NO\n");
    }
    return 0;
}

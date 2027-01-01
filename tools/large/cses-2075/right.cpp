#include <algorithm>
#include <cstdint>
#include <iostream>
#include <random>
#include <utility>
#include <vector>

using namespace std;

struct ImplicitTreap {
    vector<int> lc, rc, par, sz;
    vector<uint32_t> prio;
    vector<uint8_t> rev;
    vector<int> path;

    explicit ImplicitTreap(int n)
        : lc(n + 1, 0), rc(n + 1, 0), par(n + 1, 0), sz(n + 1, 0), prio(n + 1, 0), rev(n + 1, 0) {
        mt19937 rng(712367821);
        for (int i = 1; i <= n; ++i) {
            sz[i] = 1;
            prio[i] = rng();
        }
        path.reserve(64);
    }

    inline void pull(int u) {
        sz[u] = 1 + sz[lc[u]] + sz[rc[u]];
        if (lc[u]) par[lc[u]] = u;
        if (rc[u]) par[rc[u]] = u;
    }

    inline void push(int u) {
        if (!u || !rev[u]) return;
        swap(lc[u], rc[u]);
        if (lc[u]) rev[lc[u]] ^= 1;
        if (rc[u]) rev[rc[u]] ^= 1;
        rev[u] = 0;
    }

    void split(int u, int k, int& a, int& b) {
        if (!u) {
            a = b = 0;
            return;
        }
        push(u);
        int lsz = sz[lc[u]];
        if (k <= lsz) {
            split(lc[u], k, a, lc[u]);
            b = u;
            pull(b);
            if (a) par[a] = 0;
            par[b] = 0;
        } else {
            split(rc[u], k - lsz - 1, rc[u], b);
            a = u;
            pull(a);
            par[a] = 0;
            if (b) par[b] = 0;
        }
    }

    int merge(int a, int b) {
        if (!a || !b) {
            int r = a ? a : b;
            if (r) par[r] = 0;
            return r;
        }
        if (prio[a] > prio[b]) {
            push(a);
            rc[a] = merge(rc[a], b);
            pull(a);
            par[a] = 0;
            return a;
        } else {
            push(b);
            lc[b] = merge(a, lc[b]);
            pull(b);
            par[b] = 0;
            return b;
        }
    }

    int rank_of(int u) {
        path.clear();
        for (int cur = u; cur; cur = par[cur]) path.push_back(cur);
        for (int i = static_cast<int>(path.size()) - 1; i >= 0; --i) push(path[i]);
        int rank = sz[lc[u]] + 1;
        for (int cur = u; par[cur]; cur = par[cur]) {
            int p = par[cur];
            if (rc[p] == cur) rank += sz[lc[p]] + 1;
        }
        return rank;
    }
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n;
    if (!(cin >> n)) return 0;

    ImplicitTreap treap(n);
    int root = 0;
    for (int i = 0; i < n; ++i) {
        int x;
        cin >> x;
        root = treap.merge(root, x);
    }

    vector<pair<int, int>> ops;
    ops.reserve(n);

    for (int i = 1; i <= n; ++i) {
        int d = treap.rank_of(i);
        if (d == 1) {
            int front = 0, rest = 0;
            treap.split(root, 1, front, rest);
            root = rest;
        } else {
            ops.push_back({i, i + d - 1});
            int prefix = 0, mid_and_rest = 0, mid = 0, rest = 0;
            treap.split(root, d - 1, prefix, mid_and_rest);
            treap.split(mid_and_rest, 1, mid, rest);
            if (prefix) treap.rev[prefix] ^= 1;
            root = treap.merge(prefix, rest);
        }
    }

    cout << ops.size() << '\n';
    for (auto [a, b] : ops) {
        cout << a << ' ' << b << '\n';
    }
    return 0;
}

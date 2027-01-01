#include <bits/stdc++.h>
using namespace std;

struct Forest {
    vector<int> par, size, joined;
    Forest(int n) : par(n + 1), size(n + 1, 1) { iota(par.begin(), par.end(), 0); }
    int find(int x) const {
        while (par[x] != x) x = par[x];
        return x;
    }
    bool unite(int a, int b) {
        a = find(a);
        b = find(b);
        if (a == b) return false;
        if (size[a] < size[b]) swap(a, b);
        par[b] = a;
        size[a] += size[b];
        joined.push_back(b);
        return true;
    }
    void undo(size_t mark) {
        while (joined.size() > mark) {
            int b = joined.back();
            joined.pop_back();
            size[par[b]] -= size[b];
            par[b] = b;
        }
    }
};

struct Edge {
    int w, a, b;
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m, q;
    cin >> n >> m >> q;
    vector<Edge> edges(m);
    for (auto& e : edges) cin >> e.a >> e.b >> e.w;
    vector<array<int, 3>> asked;  // weight, set, edge
    for (int i = 0; i < q; i++) {
        int k;
        cin >> k;
        while (k--) {
            int id;
            cin >> id;
            asked.push_back({edges[id - 1].w, i, id - 1});
        }
    }
    sort(asked.begin(), asked.end());
    vector<Edge> sorted = edges;
    sort(sorted.begin(), sorted.end(), [](const Edge& x, const Edge& y) { return x.w < y.w; });

    Forest forest(n);
    vector<bool> ok(q, true);
    size_t next = 0;
    for (size_t i = 0; i < asked.size();) {
        int w = asked[i][0], set = asked[i][1];
        for (; next < sorted.size() && sorted[next].w < w; next++) forest.unite(sorted[next].a, sorted[next].b);
        size_t mark = forest.joined.size();
        for (; i < asked.size() && asked[i][0] == w && asked[i][1] == set; i++) {
            const Edge& e = edges[asked[i][2]];
            if (!forest.unite(e.a, e.b)) ok[set] = false;
        }
        forest.undo(mark);
    }
    for (int j = 0; j < q; j++) cout << (ok[j] ? "YES" : "NO") << "\n";
}

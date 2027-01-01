#include <algorithm>
#include <iostream>
#include <utility>
#include <vector>

using namespace std;

struct Frame {
    int u;
    int p;
    int idx;
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n, m;
    if (!(cin >> n >> m)) return 0;
    vector<vector<int>> adj(n + 1);
    for (int i = 0; i < m; ++i) {
        int a, b;
        cin >> a >> b;
        adj[a].push_back(b);
        adj[b].push_back(a);
    }

    vector<int> tin(n + 1, 0), low(n + 1, 0);
    int timer = 0;
    vector<pair<int, int>> bridges;
    vector<Frame> st;
    st.reserve(n);

    tin[1] = low[1] = ++timer;
    st.push_back({1, 0, 0});

    while (!st.empty()) {
        Frame &f = st.back();
        int u = f.u;
        int p = f.p;
        if (f.idx < static_cast<int>(adj[u].size())) {
            int v = adj[u][f.idx++];
            if (v == p) continue;
            if (tin[v] != 0) {
                low[u] = min(low[u], tin[v]);
            } else {
                tin[v] = low[v] = ++timer;
                st.push_back({v, u, 0});
            }
        } else {
            st.pop_back();
            if (p != 0) {
                low[p] = min(low[p], low[u]);
                if (low[u] > tin[p]) {
                    bridges.push_back({p, u});
                }
            }
        }
    }

    cout << bridges.size() << '\n';
    for (auto [a, b] : bridges) {
        cout << a << ' ' << b << '\n';
    }
    return 0;
}

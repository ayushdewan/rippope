#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m;
    if (!(cin >> n >> m)) return 0;
    vector<vector<int>> g(n + 1);
    for (int i = 0; i < m; ++i) {
        int a, b;
        cin >> a >> b;
        if (a != b) g[a].push_back(b);
    }

    vector<int> color(n + 1, 0); // 0=unvisited, 1=on stack, 2=done
    vector<int> idx(n + 1, 0);
    vector<int> pos(n + 1, -1);
    vector<int> st;
    st.reserve(n);

    for (int start = 1; start <= n; ++start) {
        if (color[start] != 0) continue;
        color[start] = 1;
        pos[start] = 0;
        st.push_back(start);
        while (!st.empty()) {
            int u = st.back();
            if (idx[u] < (int)g[u].size()) {
                int v = g[u][idx[u]++];
                if (color[v] == 0) {
                    color[v] = 1;
                    pos[v] = (int)st.size();
                    st.push_back(v);
                } else if (color[v] == 1) {
                    vector<int> cyc;
                    for (int i = pos[v]; i < (int)st.size(); ++i) cyc.push_back(st[i]);
                    cyc.push_back(v);
                    cout << cyc.size() << '\n';
                    for (int i = 0; i < (int)cyc.size(); ++i) {
                        if (i) cout << ' ';
                        cout << cyc[i];
                    }
                    cout << '\n';
                    return 0;
                }
            } else {
                color[u] = 2;
                pos[u] = -1;
                st.pop_back();
            }
        }
    }

    cout << "IMPOSSIBLE\n";
    return 0;
}

#include <bits/stdc++.h>
using namespace std;

// Right: union-find, then a knapsack that takes the groups one at a time.
int find(vector<int>& par, int x) {
    while (par[x] != x) {
        par[x] = par[par[x]];
        x = par[x];
    }
    return x;
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m;
    cin >> n >> m;
    vector<int> par(n + 1), sz(n + 1, 1);
    iota(par.begin(), par.end(), 0);
    for (int i = 0; i < m; i++) {
        int a, b;
        cin >> a >> b;
        a = find(par, a);
        b = find(par, b);
        if (a == b) continue;
        if (sz[a] < sz[b]) swap(a, b);
        par[b] = a;
        sz[a] += sz[b];
    }
    vector<bool> can(n + 1, false);
    can[0] = true;
    int total = 0;
    for (int i = 1; i <= n; i++) {
        if (find(par, i) != i) continue;
        total += sz[i];
        for (int j = total; j >= sz[i]; j--)
            if (can[j - sz[i]]) can[j] = true;
    }
    string res(n, '0');
    for (int i = 1; i <= n; i++)
        if (can[i]) res[i - 1] = '1';
    cout << res << "\n";
}

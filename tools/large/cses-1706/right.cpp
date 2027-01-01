#include <bits/stdc++.h>
using namespace std;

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
    vector<int> cnt(n + 1, 0);
    for (int i = 1; i <= n; i++)
        if (find(par, i) == i) cnt[sz[i]]++;
    static bitset<100001> can;
    can[0] = 1;
    for (int s = 1; s <= n; s++) {
        int c = cnt[s];
        for (int p = 1; c > 0; p *= 2) {
            int take = min(p, c);
            c -= take;
            can |= can << (take * s);
        }
    }
    string res(n, '0');
    for (int i = 1; i <= n; i++)
        if (can[i]) res[i - 1] = '1';
    cout << res << "\n";
}

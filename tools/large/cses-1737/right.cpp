#include <bits/stdc++.h>
using namespace std;
const int MAXN = 200005 * 2 + 200005 * 20;
int L[MAXN], R[MAXN];
long long S[MAXN];
int cnt = 0;
int n, q;
vector<long long> t;
int build(int l, int r) {
    int v = ++cnt;
    if (l == r) { S[v] = t[l]; return v; }
    int m = (l + r) / 2;
    L[v] = build(l, m);
    R[v] = build(m + 1, r);
    S[v] = S[L[v]] + S[R[v]];
    return v;
}
int upd(int u, int l, int r, int p, long long x) {
    int v = ++cnt;
    L[v] = L[u]; R[v] = R[u]; S[v] = S[u];
    if (l == r) { S[v] = x; return v; }
    int m = (l + r) / 2;
    if (p <= m) L[v] = upd(L[u], l, m, p, x);
    else R[v] = upd(R[u], m + 1, r, p, x);
    S[v] = S[L[v]] + S[R[v]];
    return v;
}
long long qry(int v, int l, int r, int a, int b) {
    if (a > r || b < l) return 0;
    if (a <= l && r <= b) return S[v];
    int m = (l + r) / 2;
    return qry(L[v], l, m, a, b) + qry(R[v], m + 1, r, a, b);
}
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    cin >> n >> q;
    t.assign(n + 1, 0);
    for (int i = 1; i <= n; i++) cin >> t[i];
    vector<int> root;
    root.push_back(build(1, n));
    while (q--) {
        int ty; cin >> ty;
        if (ty == 1) {
            int k, a; long long x; cin >> k >> a >> x;
            root[k - 1] = upd(root[k - 1], 1, n, a, x);
        } else if (ty == 2) {
            int k, a, b; cin >> k >> a >> b;
            cout << qry(root[k - 1], 1, n, a, b) << "\n";
        } else {
            int k; cin >> k;
            root.push_back(root[k - 1]);
        }
    }
}

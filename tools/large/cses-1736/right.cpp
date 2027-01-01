#include <bits/stdc++.h>
using namespace std;
typedef long long ll;
int n, q;
vector<ll> sm, st, sp;
vector<char> has;
vector<ll> t;
// lazy: add (st + sp*(i-l)) to each position i of node range [l,r]
void apply(int x, int l, int r, ll s, ll d) {
    ll len = r - l + 1;
    sm[x] += s * len + d * (len * (len - 1) / 2);
    st[x] += s; sp[x] += d;
}
void push(int x, int l, int r) {
    if (st[x] == 0 && sp[x] == 0) return;
    int m = (l + r) / 2;
    apply(2 * x, l, m, st[x], sp[x]);
    apply(2 * x + 1, m + 1, r, st[x] + sp[x] * (m + 1 - l), sp[x]);
    st[x] = sp[x] = 0;
}
void build(int x, int l, int r) {
    if (l == r) { sm[x] = t[l]; return; }
    int m = (l + r) / 2;
    build(2 * x, l, m); build(2 * x + 1, m + 1, r);
    sm[x] = sm[2 * x] + sm[2 * x + 1];
}
void upd(int x, int l, int r, int a, int b) {
    if (b < l || r < a) return;
    if (a <= l && r <= b) { apply(x, l, r, l - a + 1, 1); return; }
    push(x, l, r);
    int m = (l + r) / 2;
    upd(2 * x, l, m, a, b); upd(2 * x + 1, m + 1, r, a, b);
    sm[x] = sm[2 * x] + sm[2 * x + 1];
}
ll qry(int x, int l, int r, int a, int b) {
    if (b < l || r < a) return 0;
    if (a <= l && r <= b) return sm[x];
    push(x, l, r);
    int m = (l + r) / 2;
    return qry(2 * x, l, m, a, b) + qry(2 * x + 1, m + 1, r, a, b);
}
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    cin >> n >> q;
    t.assign(n + 1, 0);
    for (int i = 1; i <= n; i++) cin >> t[i];
    sm.assign(4 * n + 4, 0); st.assign(4 * n + 4, 0); sp.assign(4 * n + 4, 0);
    build(1, 1, n);
    while (q--) {
        int k, a, b;
        cin >> k >> a >> b;
        if (k == 1) upd(1, 1, n, a, b);
        else cout << qry(1, 1, n, a, b) << "\n";
    }
}

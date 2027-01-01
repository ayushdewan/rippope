#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    string s;
    cin >> s;
    int n = (int)s.size();
    if (n <= 1) {
        cout << -1 << '\n';
        return 0;
    }

    string t = s + char(0);
    int m = (int)t.size();
    vector<int> p(m), c(m), cnt(max(256, m), 0);
    for (int i = 0; i < m; ++i) ++cnt[(unsigned char)t[i]];
    for (int i = 1; i < 256; ++i) cnt[i] += cnt[i - 1];
    for (int i = m - 1; i >= 0; --i) p[--cnt[(unsigned char)t[i]]] = i;
    c[p[0]] = 0;
    int classes = 1;
    for (int i = 1; i < m; ++i) {
        if (t[p[i]] != t[p[i - 1]]) ++classes;
        c[p[i]] = classes - 1;
    }

    vector<int> pn(m), cn(m);
    for (int h = 0; (1 << h) < m; ++h) {
        int shift = 1 << h;
        for (int i = 0; i < m; ++i) {
            pn[i] = p[i] - shift;
            if (pn[i] < 0) pn[i] += m;
        }
        fill(cnt.begin(), cnt.begin() + classes, 0);
        for (int i = 0; i < m; ++i) ++cnt[c[pn[i]]];
        for (int i = 1; i < classes; ++i) cnt[i] += cnt[i - 1];
        for (int i = m - 1; i >= 0; --i) p[--cnt[c[pn[i]]]] = pn[i];
        cn[p[0]] = 0;
        classes = 1;
        for (int i = 1; i < m; ++i) {
            pair<int, int> cur = {c[p[i]], c[(p[i] + shift) % m]};
            pair<int, int> prv = {c[p[i - 1]], c[(p[i - 1] + shift) % m]};
            if (cur != prv) ++classes;
            cn[p[i]] = classes - 1;
        }
        c.swap(cn);
        if (classes == m) break;
    }

    // sa[0..n-1] = p[1..n]
    vector<int> sa(p.begin() + 1, p.end());
    vector<int> rnk(n);
    for (int i = 0; i < n; ++i) rnk[sa[i]] = i;

    int best_len = 0, best_pos = -1, k = 0;
    for (int i = 0; i < n; ++i) {
        if (rnk[i] == n - 1) {
            k = 0;
            continue;
        }
        int j = sa[rnk[i] + 1];
        while (i + k < n && j + k < n && s[i + k] == s[j + k]) ++k;
        if (k > best_len) {
            best_len = k;
            best_pos = i;
        }
        if (k > 0) --k;
    }

    if (best_len == 0) cout << -1 << '\n';
    else cout << s.substr(best_pos, best_len) << '\n';
    return 0;
}

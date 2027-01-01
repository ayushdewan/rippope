#include <bits/stdc++.h>
using namespace std;

struct BIT {
    int n;
    vector<int> t;
    BIT(int n = 0) : n(n), t(n + 1, 0) {}
    void add(int i, int v) {
        for (; i <= n; i += i & -i) t[i] += v;
    }
    int sum(int i) const {
        int s = 0;
        for (; i > 0; i -= i & -i) s += t[i];
        return s;
    }
};

struct Query {
    char type;
    int a, b;
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n, q;
    if (!(cin >> n >> q)) return 0;
    vector<int> p(n + 1);
    vector<int> vals;
    vals.reserve(n + q);
    for (int i = 1; i <= n; i++) {
        cin >> p[i];
        vals.push_back(p[i]);
    }

    vector<Query> qs(q);
    for (int i = 0; i < q; i++) {
        cin >> qs[i].type >> qs[i].a >> qs[i].b;
        if (qs[i].type == '!') vals.push_back(qs[i].b);
    }

    sort(vals.begin(), vals.end());
    vals.erase(unique(vals.begin(), vals.end()), vals.end());

    auto id = [&](int x) {
        return int(lower_bound(vals.begin(), vals.end(), x) - vals.begin()) + 1;
    };

    BIT bit((int)vals.size());
    for (int i = 1; i <= n; i++) bit.add(id(p[i]), 1);

    for (const auto &qr : qs) {
        if (qr.type == '!') {
            int k = qr.a, x = qr.b;
            bit.add(id(p[k]), -1);
            p[k] = x;
            bit.add(id(p[k]), 1);
        } else {
            int r = int(upper_bound(vals.begin(), vals.end(), qr.b) - vals.begin());
            int l = int(lower_bound(vals.begin(), vals.end(), qr.a) - vals.begin());
            cout << bit.sum(r) - bit.sum(l) << '\n';
        }
    }
    return 0;
}

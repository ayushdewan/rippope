#include <bits/stdc++.h>
using namespace std;

struct Line {
    long long m, b;
    long long eval(long long x) const { return m * x + b; }
};

static bool bad(const Line& l1, const Line& l2, const Line& l3) {
    // l2 is unnecessary if intersection(l1, l3) <= intersection(l1, l2)
    // (b3 - b1) / (m1 - m3) <= (b2 - b1) / (m1 - m2), with m1 > m2 > m3
    return (__int128)(l3.b - l1.b) * (l1.m - l2.m) <= (__int128)(l2.b - l1.b) * (l1.m - l3.m);
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    long long x;
    if (!(cin >> n >> x)) return 0;
    vector<long long> s(n), f(n);
    for (int i = 0; i < n; ++i) cin >> s[i];
    for (int i = 0; i < n; ++i) cin >> f[i];

    vector<Line> hull;
    hull.reserve(n + 1);
    int head = 0;
    auto add_line = [&](long long m, long long b) {
        Line nl{m, b};
        while ((int)hull.size() > head && hull.back().m == nl.m) {
            if (hull.back().b <= nl.b) return;
            hull.pop_back();
        }
        while ((int)hull.size() - head >= 2 && bad(hull[hull.size() - 2], hull.back(), nl)) {
            hull.pop_back();
        }
        hull.push_back(nl);
    };

    add_line(x, 0);
    long long ans = 0;
    for (int i = 0; i < n; ++i) {
        while (head + 1 < (int)hull.size() && hull[head + 1].eval(s[i]) <= hull[head].eval(s[i])) {
            ++head;
        }
        long long dp = hull[head].eval(s[i]);
        if (i == n - 1) ans = dp;
        else add_line(f[i], dp);
    }
    cout << ans << '\n';
    return 0;
}

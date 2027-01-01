#include <bits/stdc++.h>
using namespace std;

struct Line {
    long long m, b;
    long long eval(long long x) const { return m * x + b; }
};

static bool bad(const Line& l1, const Line& l2, const Line& l3) {
    // Slopes are strictly decreasing: l1.m > l2.m > l3.m
    return (__int128)(l3.b - l1.b) * (l1.m - l2.m) <= (__int128)(l2.b - l1.b) * (l1.m - l3.m);
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, k;
    if (!(cin >> n >> k)) return 0;
    vector<long long> P(n + 1, 0);
    for (int i = 1; i <= n; ++i) {
        long long x;
        cin >> x;
        P[i] = P[i - 1] + x;
    }

    const long long INF = (1LL << 62);
    vector<long long> dp(n + 1, INF), ndp(n + 1, INF);
    for (int i = 1; i <= n; ++i) dp[i] = P[i] * P[i];

    vector<Line> hull;
    hull.reserve(n + 1);
    for (int t = 2; t <= k; ++t) {
        hull.clear();
        int head = 0;
        fill(ndp.begin(), ndp.end(), INF);
        for (int i = t; i <= n; ++i) {
            int j = i - 1;
            Line nl{-2 * P[j], dp[j] + P[j] * P[j]};
            while ((int)hull.size() - head >= 2 && bad(hull[hull.size() - 2], hull.back(), nl)) {
                hull.pop_back();
            }
            hull.push_back(nl);
            while (head + 1 < (int)hull.size() && hull[head + 1].eval(P[i]) <= hull[head].eval(P[i])) {
                ++head;
            }
            ndp[i] = P[i] * P[i] + hull[head].eval(P[i]);
        }
        swap(dp, ndp);
    }
    cout << dp[n] << '\n';
    return 0;
}

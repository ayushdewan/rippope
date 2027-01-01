#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n;
    if (!(cin >> n)) return 0;
    vector<long long> P(n + 1, 0);
    for (int i = 1; i <= n; ++i) {
        long long x;
        cin >> x;
        P[i] = P[i - 1] + x;
    }

    // Lower convex hull of points (j, P[j]) with strictly increasing slopes.
    // Pop while slope(a, b) >= slope(b, i) so ties favor smaller j (longer subarray).
    vector<int> hull;
    hull.reserve(n + 1);
    hull.push_back(0);

    for (int i = 1; i <= n; ++i) {
        while (hull.size() >= 2) {
            int b = hull.back();
            int a = hull[hull.size() - 2];
            long long lhs = (P[b] - P[a]) * (i - b);
            long long rhs = (P[i] - P[b]) * (b - a);
            if (lhs >= rhs) {
                hull.pop_back();
            } else {
                break;
            }
        }
        int best_j = hull.back();
        if (i > 1) cout << ' ';
        cout << (i - best_j);
        hull.push_back(i);
    }
    cout << '\n';
    return 0;
}

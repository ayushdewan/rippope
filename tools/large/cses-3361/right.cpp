#include <bits/stdc++.h>
using namespace std;

struct Pt {
    long long x, y;
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n;
    if (!(cin >> n)) return 0;

    vector<long long> A(n + 1, 0), B(n + 1, 0);
    for (int i = 1; i <= n; ++i) {
        long long v;
        cin >> v;
        A[i] = A[i - 1] + v;
    }
    for (int j = 1; j <= n; ++j) {
        long long v;
        cin >> v;
        B[j] = B[j - 1] + v;
    }

    // Build upper convex hull of P_i = (i, A[i]) for i = 1..n.
    vector<Pt> hull;
    hull.reserve(n);
    for (int i = 1; i <= n; ++i) {
        Pt w{i, A[i]};
        while (hull.size() >= 2) {
            const Pt& u = hull[hull.size() - 2];
            const Pt& v = hull.back();
            if ((__int128)(v.y - u.y) * (w.x - v.x) <= (__int128)(w.y - v.y) * (v.x - u.x)) {
                hull.pop_back();
            } else {
                break;
            }
        }
        hull.push_back(w);
    }

    long long best_i = 1, best_j = 1;
    long long best_num = A[1] + B[1];
    long long best_den = 2;

    for (int j = 1; j <= n; ++j) {
        int lo = 0, hi = (int)hull.size() - 1;
        while (lo < hi) {
            int mid = (lo + hi) >> 1;
            const Pt& p0 = hull[mid];
            const Pt& p1 = hull[mid + 1];
            if ((__int128)(p1.y + B[j]) * (p0.x + j) > (__int128)(p0.y + B[j]) * (p1.x + j)) {
                lo = mid + 1;
            } else {
                hi = mid;
            }
        }
        long long num = hull[lo].y + B[j];
        long long den = hull[lo].x + j;
        if ((__int128)num * best_den > (__int128)best_num * den) {
            best_num = num;
            best_den = den;
            best_i = hull[lo].x;
            best_j = j;
        }
    }

    cout << best_i << ' ' << best_j << '\n';
    return 0;
}

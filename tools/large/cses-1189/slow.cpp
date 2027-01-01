#include <bits/stdc++.h>
using namespace std;

// Try every running surplus as the amount that goes from the last child to the first.
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    vector<long long> a(n), p(n);
    for (auto& v : a) cin >> v;
    long long pref = 0;
    for (int i = 0; i < n; ++i) {
        long long b;
        cin >> b;
        pref += a[i] - b;
        p[i] = pref;
    }
    long long best = LLONG_MAX;
    for (int i = 0; i < n; ++i) {
        long long cost = 0;
        for (int j = 0; j < n; ++j) cost += llabs(p[j] - p[i]);
        best = min(best, cost);
    }
    cout << best << '\n';
}

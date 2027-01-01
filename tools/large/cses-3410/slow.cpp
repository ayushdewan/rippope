#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    vector<long long> xs(n), ys(n);
    long long best = 0;
    for (int i = 0; i < n; i++) {
        cin >> xs[i] >> ys[i];
        for (int j = 0; j < i; j++) {
            long long dist = llabs(xs[i] - xs[j]) + llabs(ys[i] - ys[j]);
            if (dist > best) best = dist;
        }
        cout << best << '\n';
    }
    return 0;
}

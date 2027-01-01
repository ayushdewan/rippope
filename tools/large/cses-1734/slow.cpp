#include <bits/stdc++.h>
using namespace std;

// Right: each query walks over its range and marks the values it has seen.
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    cin >> n >> q;
    vector<int> x(n + 1);
    for (int i = 1; i <= n; i++) cin >> x[i];
    vector<int> vals(x.begin() + 1, x.end());
    sort(vals.begin(), vals.end());
    vals.erase(unique(vals.begin(), vals.end()), vals.end());
    for (int i = 1; i <= n; i++) x[i] = lower_bound(vals.begin(), vals.end(), x[i]) - vals.begin();
    vector<int> seen(vals.size(), -1);
    for (int i = 0; i < q; i++) {
        int a, b, count = 0;
        cin >> a >> b;
        for (int j = a; j <= b; j++)
            if (seen[x[j]] != i) {
                seen[x[j]] = i;
                count++;
            }
        cout << count << '\n';
    }
}

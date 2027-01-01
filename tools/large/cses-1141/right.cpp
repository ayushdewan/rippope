#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    vector<int> a(n);
    for (int i = 0; i < n; ++i) cin >> a[i];
    vector<int> vals = a;
    sort(vals.begin(), vals.end());
    vals.erase(unique(vals.begin(), vals.end()), vals.end());
    vector<int> last(vals.size(), -1);
    int left = 0, best = 0;
    for (int i = 0; i < n; ++i) {
        int id = int(lower_bound(vals.begin(), vals.end(), a[i]) - vals.begin());
        if (last[id] >= left) left = last[id] + 1;
        last[id] = i;
        best = max(best, i - left + 1);
    }
    cout << best << '\n';
    return 0;
}

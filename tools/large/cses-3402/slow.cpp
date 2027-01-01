#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; cin >> n;
    vector<int> x(n);
    for (auto& v : x) cin >> v;
    sort(x.begin(), x.end());
    int most = n / 2;
    // before[k], here[k]: the cheapest k pairs among the first i - 1 and the first i numbers
    vector<int> before(most + 1, INT_MAX / 2), here(most + 1, INT_MAX / 2);
    before[0] = here[0] = 0;
    for (int i = 1; i < n; i++) {
        int gap = x[i] - x[i - 1];
        for (int k = (i + 1) / 2; k >= 1; k--) before[k] = min(here[k], before[k - 1] + gap);
        swap(before, here);
    }
    for (int k = 1; k <= most; k++) cout << here[k] << " ";
    cout << "\n";
}

#include <bits/stdc++.h>
using namespace std;
// Every value counts for the subarrays that start after its last appearance: walk back to find it.
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; cin >> n;
    vector<int> x(n);
    for (int& v : x) cin >> v;
    long long ans = 0;
    for (int i = 0; i < n; i++) {
        int j = i - 1;
        while (j >= 0 && x[j] != x[i]) j--;
        ans += 1LL * (i - j) * (n - i);
    }
    cout << ans << "\n";
}

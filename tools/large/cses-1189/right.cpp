#include <algorithm>
#include <cstdlib>
#include <iostream>
#include <vector>

using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n;
    if (!(cin >> n)) return 0;
    vector<long long> a(n), b(n);
    for (int i = 0; i < n; ++i) cin >> a[i];
    for (int i = 0; i < n; ++i) cin >> b[i];

    vector<long long> p(n);
    long long pref = 0;
    for (int i = 0; i < n; ++i) {
        pref += a[i] - b[i];
        p[i] = pref;
    }

    nth_element(p.begin(), p.begin() + n / 2, p.end());
    long long med = p[n / 2];

    long long ans = 0;
    for (long long v : p) {
        ans += llabs(v - med);
    }
    cout << ans << '\n';
    return 0;
}

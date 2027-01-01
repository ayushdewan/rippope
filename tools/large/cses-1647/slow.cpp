#include <algorithm>
#include <iostream>
#include <vector>

using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n, q;
    if (!(cin >> n >> q)) return 0;
    vector<int> x(n + 1);
    for (int i = 1; i <= n; ++i) cin >> x[i];

    while (q--) {
        int a, b;
        cin >> a >> b;
        int ans = x[a];
        for (int i = a + 1; i <= b; ++i) {
            if (x[i] < ans) ans = x[i];
        }
        cout << ans << '\n';
    }
    return 0;
}

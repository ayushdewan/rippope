#include <bits/stdc++.h>
using namespace std;

// Direct brute-force scan over the salary array.
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n, q;
    if (!(cin >> n >> q)) return 0;
    vector<int> p(n + 1);
    for (int i = 1; i <= n; i++) cin >> p[i];

    while (q--) {
        char t;
        int a, b;
        cin >> t >> a >> b;
        if (t == '!') {
            p[a] = b;
        } else {
            int cnt = 0;
            for (int i = 1; i <= n; i++) {
                if (p[i] >= a && p[i] <= b) cnt++;
            }
            cout << cnt << '\n';
        }
    }
    return 0;
}

#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, q;
    cin >> n >> q;
    vector<long long> v(n + 1);
    for (int i = 1; i <= n; i++) cin >> v[i];
    while (q--) {
        int k, a, b;
        cin >> k >> a >> b;
        if (k == 1) {
            for (int i = a; i <= b; i++) v[i] += i - a + 1;
        } else {
            long long s = 0;
            for (int i = a; i <= b; i++) s += v[i];
            cout << s << "\n";
        }
    }
}

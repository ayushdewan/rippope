#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    vector<int> x(n);
    for (int i = 0; i < n; ++i) cin >> x[i];
    for (int i = 0; i < n; ++i) {
        int c1 = 0, c2 = 0, c3 = 0;
        int xi = x[i];
        for (int j = 0; j < n; ++j) {
            int y = x[j];
            if ((xi | y) == xi) ++c1;
            if ((xi & y) == xi) ++c2;
            if ((xi & y) != 0) ++c3;
        }
        cout << c1 << ' ' << c2 << ' ' << c3 << '\n';
    }
    return 0;
}

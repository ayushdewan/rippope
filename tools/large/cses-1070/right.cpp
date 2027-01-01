#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    if (n == 1) {
        cout << "1\n";
        return 0;
    }
    if (n == 2 || n == 3) {
        cout << "NO SOLUTION\n";
        return 0;
    }
    bool first = true;
    for (int x = 2; x <= n; x += 2) {
        if (!first) cout << ' ';
        cout << x;
        first = false;
    }
    for (int x = 1; x <= n; x += 2) {
        cout << ' ' << x;
    }
    cout << '\n';
    return 0;
}

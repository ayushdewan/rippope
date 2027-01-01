#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    long long n;
    if (!(cin >> n)) return 0;
    long long total = n * (n + 1) / 2;
    if (total % 2 != 0) {
        cout << "NO\n";
        return 0;
    }

    long long target = total / 2;
    vector<int> a, b;
    a.reserve(n);
    b.reserve(n);
    for (int i = (int)n; i >= 1; --i) {
        if (i <= target) {
            a.push_back(i);
            target -= i;
        } else {
            b.push_back(i);
        }
    }

    cout << "YES\n";
    cout << a.size() << "\n";
    for (size_t i = 0; i < a.size(); ++i) {
        if (i) cout << ' ';
        cout << a[i];
    }
    cout << "\n";
    cout << b.size() << "\n";
    for (size_t i = 0; i < b.size(); ++i) {
        if (i) cout << ' ';
        cout << b[i];
    }
    cout << "\n";
    return 0;
}

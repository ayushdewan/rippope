#include <bits/stdc++.h>
using namespace std;

// The greedy first set is right; the second set is "every number not found in the first".
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    long long n;
    cin >> n;
    long long total = n * (n + 1) / 2;
    if (total % 2) {
        cout << "NO\n";
        return 0;
    }
    long long target = total / 2;
    vector<int> a, b;
    for (int i = n; i >= 1; --i)
        if (i <= target) {
            a.push_back(i);
            target -= i;
        }
    for (int i = 1; i <= n; ++i) {
        bool found = false;
        for (int x : a)
            if (x == i) {
                found = true;
                break;
            }
        if (!found) b.push_back(i);
    }
    cout << "YES\n" << a.size() << '\n';
    for (int x : a) cout << x << ' ';
    cout << '\n' << b.size() << '\n';
    for (int x : b) cout << x << ' ';
    cout << '\n';
}

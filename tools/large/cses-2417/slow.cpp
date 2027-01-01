#include <bits/stdc++.h>
using namespace std;

// The greatest common divisor of every pair.
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; cin >> n;
    vector<int> a(n);
    for (auto& x : a) cin >> x;
    long long total = 0;
    for (int i = 0; i < n; i++)
        for (int j = i + 1; j < n; j++)
            total += gcd(a[i], a[j]) == 1;
    cout << total << "\n";
}

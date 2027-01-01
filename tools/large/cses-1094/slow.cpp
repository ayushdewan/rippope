#include <bits/stdc++.h>
using namespace std;
// Every element is raised to the largest of the elements up to it, looked up anew each time.
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; cin >> n;
    vector<long long> a(n);
    for (auto &v : a) cin >> v;
    long long moves = 0;
    for (int i = 0; i < n; i++) moves += *max_element(a.begin(), a.begin() + i + 1) - a[i];
    cout << moves << "\n";
}

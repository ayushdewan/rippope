#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; cin >> n;
    long long top = 0, moves = 0;
    for (int i = 0; i < n; i++) {
        long long x; cin >> x;
        top = max(top, x);
        moves += top - x;
    }
    cout << moves << "\n";
}

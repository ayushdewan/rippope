#include <bits/stdc++.h>
using namespace std;

// Look for every number in the array; a new round when it stands before the one just taken.
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; cin >> n;
    vector<int> a(n);
    for (auto& x : a) cin >> x;
    int rounds = 1, last = 0;
    for (int v = 1; v <= n; v++) {
        int at = find(a.begin(), a.end(), v) - a.begin();
        if (at < last) rounds++;
        last = at;
    }
    cout << rounds << "\n";
}

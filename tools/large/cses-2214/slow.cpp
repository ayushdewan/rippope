#include <bits/stdc++.h>
using namespace std;

// Independent O(n^2) construction: insert 1..n one by one at the offset that adds min(k, x-1) inversions.
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    long long k;
    if (!(cin >> n >> k)) return 0;
    vector<int> perm;
    perm.reserve(n);
    for (int x = 1; x <= n; ++x) {
        long long take = min(k, (long long)(x - 1));
        int pos = (int)((x - 1) - take);
        perm.insert(perm.begin() + pos, x);
        k -= take;
    }
    for (int i = 0; i < n; ++i) {
        if (i) cout << ' ';
        cout << perm[i];
    }
    cout << '\n';
    return 0;
}

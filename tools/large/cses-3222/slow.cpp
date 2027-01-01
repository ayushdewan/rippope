#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, k; cin >> n >> k;
    vector<int> x(n);
    for (int& v : x) cin >> v;
    int distinct = 0;
    for (int i = 0; i < n; i++) {
        if (i >= k) {
            // the value that leaves: is there another copy in what stays?
            int j = i - k + 1;
            if (count(x.begin() + j, x.begin() + i, x[i - k]) == 0) j = i;
            if (j == i) distinct--;
        }
        int j = max(0, i - k + 1);
        if (count(x.begin() + j, x.begin() + i, x[i]) == 0) j = i;
        if (j == i) distinct++;
        if (i >= k - 1) cout << distinct << (i + 1 < n ? " " : "\n");
    }
}

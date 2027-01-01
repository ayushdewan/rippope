// Sorts the suffixes by comparing them directly, then takes the common prefixes of neighbours (Kasai).
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    string s;
    cin >> s;
    int n = s.size();
    string_view all = s;
    vector<int> order(n);
    iota(order.begin(), order.end(), 0);
    sort(order.begin(), order.end(), [&](int a, int b) { return all.substr(a) < all.substr(b); });
    vector<int> rank(n), diff(n + 2, 0);
    for (int i = 0; i < n; i++) rank[order[i]] = i;
    for (int a = 0, common = 0; a < n; a++) {
        if (rank[a]) {
            int b = order[rank[a] - 1];
            while (a + common < n && b + common < n && s[a + common] == s[b + common]) common++;
        } else common = 0;
        diff[common + 1]++;
        diff[n - a + 1]--;
        if (common) common--;
    }
    int count = 0;
    for (int length = 1; length <= n; length++) {
        count += diff[length];
        cout << count << (length < n ? " " : "\n");
    }
}

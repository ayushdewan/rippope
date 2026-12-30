#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; cin >> n;
    vector<int> s(n), c(n);
    for (auto& x : s) cin >> x;
    for (auto& x : c) cin >> x;
    int best = INT_MAX;
    for (int i = 0; i < n; i++)
        for (int j = i + 1; j < n; j++)
            if (s[i] < s[j])
                for (int k = j + 1; k < n; k++)
                    if (s[j] < s[k]) best = min(best, c[i] + c[j] + c[k]);
    cout << (best == INT_MAX ? -1 : best) << "\n";
}

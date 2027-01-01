#include <bits/stdc++.h>
using namespace std;

// Independent witness: directly simulates the journey from each starting planet.
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n;
    if (!(cin >> n)) return 0;
    vector<int> t(n + 1);
    for (int i = 1; i <= n; ++i) cin >> t[i];

    vector<int> seen(n + 1, 0);
    for (int s = 1; s <= n; ++s) {
        int cur = s;
        int steps = 0;
        while (seen[cur] != s) {
            seen[cur] = s;
            cur = t[cur];
            ++steps;
        }
        if (s > 1) cout << ' ';
        cout << steps;
    }
    cout << '\n';
    return 0;
}

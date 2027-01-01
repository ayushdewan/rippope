#include <bits/stdc++.h>
using namespace std;

// Directly follows the definition: for each employee, walk up their chain of bosses to 1.
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n;
    cin >> n;
    vector<int> boss(n + 1, 0);
    for (int i = 2; i <= n; ++i) {
        cin >> boss[i];
    }

    vector<int> sub(n + 1, 0);
    for (int i = 2; i <= n; ++i) {
        int cur = boss[i];
        while (cur != 0) {
            ++sub[cur];
            cur = boss[cur];
        }
    }

    for (int i = 1; i <= n; ++i) {
        if (i > 1) cout << ' ';
        cout << sub[i];
    }
    cout << '\n';
    return 0;
}

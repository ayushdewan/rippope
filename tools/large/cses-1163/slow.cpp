#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int x, n;
    if (!(cin >> x >> n)) return 0;
    vector<int> lights = {0, x};
    for (int i = 0; i < n; ++i) {
        int p;
        cin >> p;
        auto it = lower_bound(lights.begin(), lights.end(), p);
        lights.insert(it, p);
        int best = 0;
        for (size_t j = 1; j < lights.size(); ++j) {
            best = max(best, lights[j] - lights[j - 1]);
        }
        if (i) cout << ' ';
        cout << best;
    }
    cout << '\n';
    return 0;
}

#include <algorithm>
#include <iostream>
#include <utility>
#include <vector>

using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n;
    if (!(cin >> n)) return 0;

    vector<int> a(n);
    for (int i = 0; i < n; ++i) cin >> a[i];

    vector<pair<int, int>> ops;
    for (int i = 0; i < n; ++i) {
        int pos = static_cast<int>(find(a.begin() + i, a.end(), i + 1) - a.begin());
        if (pos > i) {
            ops.push_back({i + 1, pos + 1});
            reverse(a.begin() + i, a.begin() + pos + 1);
        }
    }

    cout << ops.size() << '\n';
    for (auto [l, r] : ops) {
        cout << l << ' ' << r << '\n';
    }
    return 0;
}

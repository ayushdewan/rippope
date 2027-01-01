#include <bits/stdc++.h>
using namespace std;

struct Range {
    int x, y, id;
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    vector<Range> a(n);
    for (int i = 0; i < n; ++i) {
        cin >> a[i].x >> a[i].y;
        a[i].id = i;
    }
    sort(a.begin(), a.end(), [](const Range& p, const Range& q) {
        if (p.x != q.x) return p.x < q.x;
        return p.y > q.y;
    });
    vector<int> contains(n, 0), contained(n, 0);
    int max_y = 0;
    for (int i = 0; i < n; ++i) {
        if (a[i].y <= max_y) contained[a[i].id] = 1;
        max_y = max(max_y, a[i].y);
    }
    int min_y = INT_MAX;
    for (int i = n - 1; i >= 0; --i) {
        if (a[i].y >= min_y) contains[a[i].id] = 1;
        min_y = min(min_y, a[i].y);
    }
    for (int i = 0; i < n; ++i) {
        if (i) cout << ' ';
        cout << contains[i];
    }
    cout << '\n';
    for (int i = 0; i < n; ++i) {
        if (i) cout << ' ';
        cout << contained[i];
    }
    cout << '\n';
    return 0;
}

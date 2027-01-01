#include <bits/stdc++.h>
using namespace std;

// Direct O(H * V) pairwise check between horizontal and vertical segments.
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    vector<array<int, 3>> hs, vs; // (x1, x2, y) and (y1, y2, x)
    for (int i = 0; i < n; ++i) {
        int x1, y1, x2, y2;
        cin >> x1 >> y1 >> x2 >> y2;
        if (y1 == y2) hs.push_back({x1, x2, y1});
        else vs.push_back({y1, y2, x1});
    }
    long long ans = 0;
    for (auto& h : hs) {
        for (auto& v : vs) {
            if (h[0] < v[2] && v[2] < h[1] && v[0] < h[2] && h[2] < v[1]) {
                ++ans;
            }
        }
    }
    cout << ans << '\n';
    return 0;
}

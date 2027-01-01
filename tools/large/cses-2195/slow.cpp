#include <bits/stdc++.h>
using namespace std;
typedef long long ll;

// Gift wrapping: from each point of the hull, look at every point not yet used to find the next one.
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    vector<ll> x(n), y(n);
    int start = 0;
    for (int i = 0; i < n; i++) {
        cin >> x[i] >> y[i];
        if (x[i] < x[start] || (x[i] == x[start] && y[i] < y[start])) start = i;
    }
    vector<int> left(n), hull;
    iota(left.begin(), left.end(), 0);
    int at = start;
    ll px = 0, py = 0; // the side just walked
    do {
        int best = -1, where = -1;
        for (int k = 0; k < (int)left.size(); k++) {
            int i = left[k];
            if (i == at) continue;
            ll dx = x[i] - x[at], dy = y[i] - y[at];
            if (px * dy == py * dx && px * dx + py * dy < 0) continue; // straight back
            if (best < 0) { best = i; where = k; continue; }
            ll ax = x[best] - x[at], ay = y[best] - y[at], bx = x[i] - x[at], by = y[i] - y[at];
            ll c = ax * by - ay * bx;
            if (c < 0 || (c == 0 && llabs(bx) + llabs(by) < llabs(ax) + llabs(ay))) { best = i; where = k; }
        }
        px = x[best] - x[at];
        py = y[best] - y[at];
        at = best;
        hull.push_back(at);
        left[where] = left.back();
        left.pop_back();
    } while (at != start);
    cout << hull.size() << "\n";
    for (int i : hull) cout << x[i] << " " << y[i] << "\n";
}

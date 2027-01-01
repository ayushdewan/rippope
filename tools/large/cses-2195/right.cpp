#include <bits/stdc++.h>
using namespace std;
typedef long long ll;
typedef pair<ll, ll> P;

static ll cross(const P& o, const P& a, const P& b) {
    __int128 c = (__int128)(a.first - o.first) * (b.second - o.second) -
                 (__int128)(a.second - o.second) * (b.first - o.first);
    return c > 0 ? 1 : c < 0 ? -1 : 0;
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    vector<P> p(n);
    for (auto& [x, y] : p) cin >> x >> y;
    sort(p.begin(), p.end());
    vector<P> h;
    for (int i = 0; i < n; i++) {
        while (h.size() >= 2 && cross(h[h.size() - 2], h.back(), p[i]) < 0) h.pop_back();
        h.push_back(p[i]);
    }
    size_t low = h.size() + 1;
    for (int i = n - 2; i >= 0; i--) {
        while (h.size() >= low && cross(h[h.size() - 2], h.back(), p[i]) < 0) h.pop_back();
        h.push_back(p[i]);
    }
    h.pop_back();
    sort(h.begin(), h.end());
    h.erase(unique(h.begin(), h.end()), h.end());
    cout << h.size() << "\n";
    for (auto& [x, y] : h) cout << x << " " << y << "\n";
}

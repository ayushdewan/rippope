#include <bits/stdc++.h>
using namespace std;

struct Event {
    int x;
    int type; // 0: remove h, 1: query v, 2: add h
    int y1, y2;
    bool operator<(const Event& o) const {
        if (x != o.x) return x < o.x;
        return type < o.type;
    }
};

struct BIT {
    int n;
    vector<int> f;
    explicit BIT(int n) : n(n), f(n + 1, 0) {}
    void add(int i, int d) {
        for (; i <= n; i += i & -i) f[i] += d;
    }
    int sum(int i) const {
        int s = 0;
        for (; i > 0; i -= i & -i) s += f[i];
        return s;
    }
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    vector<Event> events;
    events.reserve(2 * n);
    vector<int> ys;
    ys.reserve(2 * n);

    for (int i = 0; i < n; ++i) {
        int x1, y1, x2, y2;
        cin >> x1 >> y1 >> x2 >> y2;
        if (y1 == y2) {
            events.push_back({x1, 2, y1, y1});
            events.push_back({x2, 0, y1, y1});
            ys.push_back(y1);
        } else {
            events.push_back({x1, 1, y1, y2});
            ys.push_back(y1);
            ys.push_back(y2);
        }
    }
    sort(ys.begin(), ys.end());
    ys.erase(unique(ys.begin(), ys.end()), ys.end());
    auto get_y = [&](int y) {
        return (int)(lower_bound(ys.begin(), ys.end(), y) - ys.begin()) + 1;
    };

    sort(events.begin(), events.end());
    BIT bit((int)ys.size());
    long long ans = 0;
    for (const auto& e : events) {
        if (e.type == 2) {
            bit.add(get_y(e.y1), 1);
        } else if (e.type == 0) {
            bit.add(get_y(e.y1), -1);
        } else {
            int l = get_y(e.y1);
            int r = get_y(e.y2);
            ans += bit.sum(r) - bit.sum(l - 1);
        }
    }
    cout << ans << '\n';
    return 0;
}

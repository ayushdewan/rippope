#include <bits/stdc++.h>
using namespace std;

struct Event {
    int x, ly, ry, delta;
    bool operator<(const Event& o) const { return x < o.x; }
};

vector<int> ys;
vector<int> cnt;
vector<long long> len;

void pull(int node, int l, int r) {
    if (cnt[node] > 0) {
        len[node] = ys[r + 1] - ys[l];
    } else if (l == r) {
        len[node] = 0;
    } else {
        len[node] = len[node * 2] + len[node * 2 + 1];
    }
}

void update(int node, int l, int r, int ql, int qr, int delta) {
    if (ql <= l && r <= qr) {
        cnt[node] += delta;
        pull(node, l, r);
        return;
    }
    int mid = (l + r) >> 1;
    if (ql <= mid) update(node * 2, l, mid, ql, qr, delta);
    if (qr > mid) update(node * 2 + 1, mid + 1, r, ql, qr, delta);
    pull(node, l, r);
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    vector<array<int, 4>> rects(n);
    ys.reserve(2 * n);
    for (int i = 0; i < n; ++i) {
        cin >> rects[i][0] >> rects[i][1] >> rects[i][2] >> rects[i][3];
        ys.push_back(rects[i][1]);
        ys.push_back(rects[i][3]);
    }
    sort(ys.begin(), ys.end());
    ys.erase(unique(ys.begin(), ys.end()), ys.end());
    int M = (int)ys.size() - 1;
    vector<Event> events;
    events.reserve(2 * n);
    for (auto &r : rects) {
        int ly = (int)(lower_bound(ys.begin(), ys.end(), r[1]) - ys.begin());
        int ry = (int)(lower_bound(ys.begin(), ys.end(), r[3]) - ys.begin());
        events.push_back({r[0], ly, ry - 1, 1});
        events.push_back({r[2], ly, ry - 1, -1});
    }
    sort(events.begin(), events.end());
    cnt.assign(4 * M + 4, 0);
    len.assign(4 * M + 4, 0);
    long long area = 0;
    int prev_x = events[0].x;
    for (const auto &e : events) {
        if (e.x > prev_x) {
            area += (long long)(e.x - prev_x) * len[1];
            prev_x = e.x;
        }
        update(1, 0, M - 1, e.ly, e.ry, e.delta);
    }
    cout << area << '\n';
    return 0;
}

#include <bits/stdc++.h>
using namespace std;
typedef long long ll;

const int X = 100001;
struct Line {
    ll a, b;
    ll at(ll x) const { return a * x + b; }
};
const ll NONE = LLONG_MIN;
Line t[4 * X];
bool has[4 * X];

void push(int v, int lo, int hi, Line f) {
    while (true) {
        if (!has[v]) { t[v] = f; has[v] = true; return; }
        int mid = (lo + hi) / 2;
        if (f.at(mid) > t[v].at(mid)) swap(f, t[v]);
        if (lo == hi) return;
        if (f.at(lo) > t[v].at(lo)) v = 2 * v, hi = mid;
        else v = 2 * v + 1, lo = mid + 1;
    }
}

void add(int v, int lo, int hi, int l, int r, Line f) {
    if (r < lo || hi < l) return;
    if (l <= lo && hi <= r) { push(v, lo, hi, f); return; }
    int mid = (lo + hi) / 2;
    add(2 * v, lo, mid, l, r, f);
    add(2 * v + 1, mid + 1, hi, l, r, f);
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    while (n--) {
        int type;
        cin >> type;
        if (type == 1) {
            ll a, b;
            int l, r;
            cin >> a >> b >> l >> r;
            add(1, 0, X - 1, l, r, {a, b});
        } else {
            int x;
            cin >> x;
            int v = 1, lo = 0, hi = X - 1;
            ll best = NONE;
            while (true) {
                if (has[v]) best = max(best, t[v].at(x));
                if (lo == hi) break;
                int mid = (lo + hi) / 2;
                if (x <= mid) v = 2 * v, hi = mid;
                else v = 2 * v + 1, lo = mid + 1;
            }
            if (best == NONE) cout << "NO\n";
            else cout << best << "\n";
        }
    }
}

#include <bits/stdc++.h>
using namespace std;
typedef long long ll;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int t; cin >> t;
    for (int tc = 1; tc <= t; tc++) {
        ll R, k; int n; cin >> R >> k >> n;
        deque<ll> q(n);
        for (auto &x : q) cin >> x;
        ll total = 0;
        for (ll r = 0; r < R; r++) {  // plays every ride
            ll load = 0; int c = 0;
            while (c < n && load + q.front() <= k) { load += q.front(); q.push_back(q.front()); q.pop_front(); c++; }
            total += load;
        }
        cout << "Case #" << tc << ": " << total << "\n";
    }
}

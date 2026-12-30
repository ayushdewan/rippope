#include <bits/stdc++.h>
using namespace std;
typedef long long ll;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int t; cin >> t;
    for (int tc = 1; tc <= t; tc++) {
        int b; ll n; cin >> b >> n;
        vector<ll> m(b); for (auto &x : m) cin >> x;
        priority_queue<pair<ll, int>, vector<pair<ll, int>>, greater<>> free;  // when each barber is free
        for (int i = 0; i < b; i++) free.push({0, i});
        int who = 0;
        for (ll i = 0; i < n; i++) { auto [time, k] = free.top(); free.pop(); who = k + 1; free.push({time + m[k], k}); }
        cout << "Case #" << tc << ": " << who << "\n";
    }
}

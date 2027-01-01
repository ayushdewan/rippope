#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, a, b;
    cin >> n >> a >> b;
    vector<long long> pref(n + 1, 0);
    for (int i = 1; i <= n; i++) { long long x; cin >> x; pref[i] = pref[i - 1] + x; }
    deque<int> starts;
    long long best = LLONG_MIN;
    for (int r = a; r <= n; r++) {
        while (!starts.empty() && pref[starts.back()] >= pref[r - a]) starts.pop_back();
        starts.push_back(r - a);
        if (starts.front() < r - b) starts.pop_front();
        best = max(best, pref[r] - pref[starts.front()]);
    }
    cout << best << "\n";
}

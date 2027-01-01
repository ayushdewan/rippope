#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    long long k;
    if (!(cin >> n >> k)) return 0;
    vector<int> a(n);
    for (int i = 0; i < n; ++i) cin >> a[i];

    int win = (int)min<long long>(k, n);
    priority_queue<int, vector<int>, greater<int>> pq;
    for (int i = 0; i < win; ++i) pq.push(a[i]);

    for (int i = 0; i < n; ++i) {
        if (i + win < n) pq.push(a[i + win]);
        if (i) cout << ' ';
        cout << pq.top();
        pq.pop();
    }
    cout << '\n';
    return 0;
}

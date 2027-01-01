#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    vector<long long> x(n);
    for (auto& v : x) cin >> v;
    sort(x.begin(), x.end());

    // The gaps between neighbours, as a linked list with a wall at each end.
    int m = n - 1;
    vector<long long> d(m + 2, 0);
    vector<int> left(m + 2), right(m + 2);
    vector<bool> gone(m + 2, false);
    priority_queue<pair<long long, int>, vector<pair<long long, int>>, greater<>> heap;
    for (int i = 1; i <= m; i++) {
        d[i] = x[i] - x[i - 1];
        left[i] = i - 1;
        right[i] = i + 1;
        heap.push({d[i], i});
    }
    auto erase = [&](int j) {
        if (j < 1 || j > m) return;
        gone[j] = true;
        right[left[j]] = right[j];
        left[right[j]] = left[j];
    };
    long long total = 0;
    for (int k = 0; k < n / 2;) {
        auto [v, i] = heap.top();
        heap.pop();
        if (gone[i] || v != d[i]) continue;
        total += v;
        k++;
        cout << total << " ";
        int l = left[i], r = right[i];
        if (l == 0 || r == m + 1) {
            erase(l);
            erase(r);
            erase(i);
        } else {
            d[i] = d[l] + d[r] - d[i];
            erase(l);
            erase(r);
            heap.push({d[i], i});
        }
    }
    cout << "\n";
}

#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    string s;
    if (!(cin >> s)) return 0;
    int n = (int)s.size();
    int m;
    cin >> m;

    set<int> diff;
    diff.insert(0);
    diff.insert(n);
    for (int i = 1; i < n; ++i) {
        if (s[i] != s[i - 1]) diff.insert(i);
    }

    vector<int> cnt(n + 1, 0);
    priority_queue<int> pq;
    auto add_len = [&](int len) {
        cnt[len]++;
        pq.push(len);
    };
    auto rem_len = [&](int len) {
        cnt[len]--;
    };
    for (auto it = diff.begin(); next(it) != diff.end(); ++it) {
        add_len(*next(it) - *it);
    }

    auto toggle = [&](int pos) {
        if (pos <= 0 || pos >= n) return;
        auto it = diff.find(pos);
        if (it != diff.end()) {
            int L = *prev(it);
            int R = *next(it);
            rem_len(pos - L);
            rem_len(R - pos);
            add_len(R - L);
            diff.erase(it);
        } else {
            auto [nit, _] = diff.insert(pos);
            int L = *prev(nit);
            int R = *next(nit);
            rem_len(R - L);
            add_len(pos - L);
            add_len(R - pos);
        }
    };

    for (int i = 0; i < m; ++i) {
        int x;
        cin >> x;
        int p = x - 1;
        toggle(p);
        toggle(p + 1);
        while (!pq.empty() && cnt[pq.top()] == 0) pq.pop();
        if (i) cout << ' ';
        cout << pq.top();
    }
    cout << '\n';
    return 0;
}

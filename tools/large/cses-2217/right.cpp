#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m;
    cin >> n >> m;
    vector<int> x(n + 1), pos(n + 1);
    for (int i = 1; i <= n; i++) {
        cin >> x[i];
        pos[x[i]] = i;
    }
    int rounds = 1;
    for (int v = 2; v <= n; v++) {
        if (pos[v] < pos[v - 1]) rounds++;
    }
    while (m--) {
        int a, b;
        cin >> a >> b;
        int u = x[a], v = x[b];
        int cand[4] = {u, u + 1, v, v + 1};
        sort(cand, cand + 4);
        int k = (int)(unique(cand, cand + 4) - cand);
        for (int i = 0; i < k; i++) {
            int val = cand[i];
            if (val >= 2 && val <= n && pos[val] < pos[val - 1]) rounds--;
        }
        swap(x[a], x[b]);
        pos[x[a]] = a;
        pos[x[b]] = b;
        for (int i = 0; i < k; i++) {
            int val = cand[i];
            if (val >= 2 && val <= n && pos[val] < pos[val - 1]) rounds++;
        }
        cout << rounds << "\n";
    }
    return 0;
}

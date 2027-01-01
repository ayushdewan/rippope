#include <bits/stdc++.h>
using namespace std;

// Keep where every number stands, and count the rounds anew after each swap.
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, m; cin >> n >> m;
    vector<int> x(n + 1), pos(n + 1);
    for (int i = 1; i <= n; i++) { cin >> x[i]; pos[x[i]] = i; }
    while (m--) {
        int a, b; cin >> a >> b;
        swap(x[a], x[b]);
        pos[x[a]] = a; pos[x[b]] = b;
        int rounds = 1;
        for (int v = 2; v <= n; v++) rounds += pos[v] < pos[v - 1];
        cout << rounds << "\n";
    }
}

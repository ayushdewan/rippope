// Adds every apple to every banana.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int k, n, m;
    cin >> k >> n >> m;
    vector<int> a(n), b(m);
    for (int& x : a) cin >> x;
    for (int& x : b) cin >> x;
    vector<long long> ways(2 * k + 1, 0);
    for (int x : a)
        for (int y : b) ways[x + y]++;
    for (int w = 2; w <= 2 * k; w++) cout << ways[w] << (w < 2 * k ? " " : "\n");
}

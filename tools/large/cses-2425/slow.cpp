#include <bits/stdc++.h>
using namespace std;
// Every move walks over all coins from the heaviest one and adds up who is ahead; it stops when both sides have been ahead.
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; cin >> n;
    vector<int> side(n + 1, 0);
    for (int i = 0; i < n; i++) {
        int c, s; cin >> c >> s;
        side[c] = s == 1 ? 1 : -1;
        int sum = 0; bool left = false, right = false;
        for (int v = n; v >= 1; v--) {
            sum += side[v];
            if (sum > 0) left = true;
            else if (sum < 0) { right = true; }
            if (left && right) break;
        }
        cout << (!right ? ">\n" : !left ? "<\n" : "?\n");
    }
}

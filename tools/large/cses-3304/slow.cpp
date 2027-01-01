#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, q; cin >> n >> q;
    vector<int> h(n + 1), up(n + 1, n + 1), st;
    for (int i = 1; i <= n; i++) cin >> h[i];
    for (int i = n; i >= 1; i--) {
        while (!st.empty() && h[st.back()] <= h[i]) st.pop_back();
        if (!st.empty()) up[i] = st.back();
        st.push_back(i);
    }
    while (q--) {
        int a, b; cin >> a >> b;
        int seen = 1;
        while (up[a] <= b) a = up[a], seen++;
        cout << seen << "\n";
    }
}

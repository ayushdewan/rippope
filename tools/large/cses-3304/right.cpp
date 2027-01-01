#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n, q;
    if (!(cin >> n >> q)) return 0;
    vector<int> h(n + 1);
    for (int i = 1; i <= n; ++i) cin >> h[i];

    constexpr int LOG = 18;
    vector<vector<int>> up(LOG, vector<int>(n + 2, n + 1));

    vector<int> st;
    st.reserve(n);
    for (int i = n; i >= 1; --i) {
        while (!st.empty() && h[st.back()] <= h[i]) st.pop_back();
        up[0][i] = st.empty() ? (n + 1) : st.back();
        st.push_back(i);
    }

    for (int p = 1; p < LOG; ++p) {
        for (int i = 1; i <= n; ++i) {
            up[p][i] = up[p - 1][up[p - 1][i]];
        }
    }

    while (q--) {
        int a, b;
        cin >> a >> b;
        int cur = a;
        int ans = 1;
        for (int p = LOG - 1; p >= 0; --p) {
            if (up[p][cur] <= b) {
                cur = up[p][cur];
                ans += (1 << p);
            }
        }
        cout << ans << '\n';
    }
    return 0;
}

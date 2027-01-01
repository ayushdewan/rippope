#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n, m;
    if (!(cin >> n >> m)) return 0;
    vector<string> g(n);
    for (int i = 0; i < n; ++i) cin >> g[i];

    vector<int> H(m + 1, 0);
    // diff[h][W] tracks range additions on h for maximal horizontal runs of width W.
    vector<vector<int>> diff(n + 2, vector<int>(m + 2, 0));
    vector<int> st;
    st.reserve(m + 1);

    for (int r = 0; r < n; ++r) {
        for (int c = 0; c < m; ++c) {
            H[c] = (g[r][c] == '.') ? H[c] + 1 : 0;
        }
        H[m] = 0;
        st.clear();
        for (int c = 0; c <= m; ++c) {
            int cur = H[c];
            while (!st.empty() && H[st.back()] >= cur) {
                int idx = st.back();
                st.pop_back();
                int L = st.empty() ? -1 : st.back();
                int hi = H[idx];
                int lo = max(cur, L >= 0 ? H[L] : 0);
                if (hi > lo) {
                    int W = c - L - 1;
                    diff[hi][W] += 1;
                    diff[lo][W] -= 1;
                }
            }
            st.push_back(c);
        }
    }

    // Sweep height downward to get exact count of maximal runs of width W at each height h
    for (int h = n; h >= 1; --h) {
        for (int w = 1; w <= m; ++w) {
            diff[h][w] += diff[h + 1][w];
        }
    }

    // For each height h, double suffix sum over width turns run counts into rectangle counts
    for (int h = 1; h <= n; ++h) {
        vector<int> ans(m + 1, 0);
        int s1 = 0, s2 = 0;
        for (int w = m; w >= 1; --w) {
            s1 += diff[h][w];
            s2 += s1;
            ans[w] = s2;
        }
        for (int w = 1; w <= m; ++w) {
            if (w > 1) cout << ' ';
            cout << ans[w];
        }
        cout << '\n';
    }
    return 0;
}

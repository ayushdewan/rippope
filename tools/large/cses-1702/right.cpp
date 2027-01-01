#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n;
    cin >> n;
    vector<int> pre(n), in(n), in_pos(n + 1);
    for (int i = 0; i < n; ++i) cin >> pre[i];
    for (int i = 0; i < n; ++i) {
        cin >> in[i];
        in_pos[in[i]] = i;
    }

    struct Frame {
        int pre_l, in_l, len;
    };
    vector<Frame> st;
    st.reserve(n);
    st.push_back({0, 0, n});

    vector<int> rev_post;
    rev_post.reserve(n);
    while (!st.empty()) {
        auto [pl, il, len] = st.back();
        st.pop_back();
        int root = pre[pl];
        rev_post.push_back(root);
        int left_len = in_pos[root] - il;
        int right_len = len - 1 - left_len;
        if (left_len > 0) st.push_back({pl + 1, il, left_len});
        if (right_len > 0) st.push_back({pl + 1 + left_len, il + left_len + 1, right_len});
    }

    reverse(rev_post.begin(), rev_post.end());
    for (int i = 0; i < n; ++i) {
        if (i > 0) cout << ' ';
        cout << rev_post[i];
    }
    cout << '\n';
    return 0;
}

#include <bits/stdc++.h>
using namespace std;

// Explicitly builds left/right child pointers by linear search in inorder,
// then runs a separate postorder traversal on the constructed binary tree.
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n;
    cin >> n;
    vector<int> pre(n), in(n);
    for (int i = 0; i < n; ++i) cin >> pre[i];
    for (int i = 0; i < n; ++i) cin >> in[i];

    vector<int> lc(n + 1, 0), rc(n + 1, 0);
    function<int(int, int, int)> build = [&](int pl, int il, int len) -> int {
        if (len <= 0) return 0;
        int root = pre[pl];
        int mid = il;
        while (in[mid] != root) ++mid;
        int lsz = mid - il;
        int rsz = len - 1 - lsz;
        lc[root] = build(pl + 1, il, lsz);
        rc[root] = build(pl + 1 + lsz, mid + 1, rsz);
        return root;
    };

    int root = build(0, 0, n);
    vector<int> post;
    post.reserve(n);
    function<void(int)> dfs = [&](int u) {
        if (!u) return;
        dfs(lc[u]);
        dfs(rc[u]);
        post.push_back(u);
    };
    dfs(root);

    for (int i = 0; i < n; ++i) {
        if (i > 0) cout << ' ';
        cout << post[i];
    }
    cout << '\n';
    return 0;
}

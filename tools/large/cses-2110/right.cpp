#include <bits/stdc++.h>
using namespace std;

struct State {
    int len = 0, link = -1;
    array<int, 26> next{};  // 0 means no edge: no edge ever leads back to the start
};

int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    string s;
    cin >> s;
    int n = s.size();
    vector<State> st(1);
    st.reserve(2 * n + 1);
    int last = 0;
    for (char ch : s) {
        int c = ch - 'a';
        int cur = st.size();
        st.push_back({st[last].len + 1, 0});
        int p = last;
        while (p != -1 && !st[p].next[c]) {
            st[p].next[c] = cur;
            p = st[p].link;
        }
        if (p != -1) {
            int q = st[p].next[c];
            if (st[p].len + 1 == st[q].len) {
                st[cur].link = q;
            } else {
                int clone = st.size();
                st.push_back(st[q]);
                st[clone].len = st[p].len + 1;
                while (p != -1 && st[p].next[c] == q) {
                    st[p].next[c] = clone;
                    p = st[p].link;
                }
                st[q].link = st[cur].link = clone;
            }
        }
        last = cur;
    }
    // every state stands for one substring of each length in a range
    vector<int> diff(n + 2, 0);
    for (size_t v = 1; v < st.size(); v++) {
        diff[st[st[v].link].len + 1]++;
        diff[st[v].len + 1]--;
    }
    int count = 0;
    for (int length = 1; length <= n; length++) {
        count += diff[length];
        cout << count << (length < n ? " " : "\n");
    }
}

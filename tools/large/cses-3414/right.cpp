#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, k;
    cin >> n >> k;
    string row, prv;
    vector<int> h(n), st(n);
    vector<long long> s(n), total(26);
    for (int i = 0; i < n; i++) {
        cin >> row;
        for (int j = 0; j < n; j++) h[j] = (i && row[j] == prv[j]) ? h[j] + 1 : 1;
        int top = 0, start = 0;
        for (int j = 0; j < n; j++) {
            if (j && row[j] != row[j - 1]) { top = 0; start = j; }
            while (top && h[st[top - 1]] >= h[j]) top--;
            if (top) s[j] = s[st[top - 1]] + (long long)h[j] * (j - st[top - 1]);
            else s[j] = (long long)h[j] * (j - start + 1);
            st[top++] = j;
            total[row[j] - 'A'] += s[j];
        }
        prv = row;
    }
    for (int c = 0; c < k; c++) cout << total[c] << "\n";
}

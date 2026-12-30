#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; string res, w; cin >> n >> res;
    vector<int> fail;
    while (--n) {
        cin >> w;
        int m = w.size(), k = 0;
        fail.assign(m, 0);
        for (int i = 1; i < m; i++) {
            while (k && w[i] != w[k]) k = fail[k - 1];
            if (w[i] == w[k]) k++;
            fail[i] = k;
        }
        k = 0;
        for (size_t i = res.size() - min(res.size(), w.size()); i < res.size(); i++) {
            while (k && (k == m || res[i] != w[k])) k = fail[k - 1];
            if (res[i] == w[k]) k++;
        }
        res += w.substr(k);
    }
    cout << res << "\n";
}

#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n, q;
    cin >> n >> q;
    vector<vector<long long>> arrays(1, vector<long long>(n));
    for (auto &v : arrays[0]) cin >> v;
    while (q--) {
        int type;
        cin >> type;
        if (type == 1) {
            int k, a; long long x;
            cin >> k >> a >> x;
            arrays[k - 1][a - 1] = x;
        } else if (type == 2) {
            int k, a, b;
            cin >> k >> a >> b;
            long long s = 0;
            for (int i = a - 1; i < b; i++) s += arrays[k - 1][i];
            cout << s << "\n";
        } else {
            int k;
            cin >> k;
            vector<long long> c = arrays[k - 1];
            arrays.push_back(c);
        }
    }
}

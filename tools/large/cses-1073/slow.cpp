#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    cin >> n;
    vector<int> tops;
    for (int i = 0; i < n; ++i) {
        int x;
        cin >> x;
        size_t j = 0;
        while (j < tops.size() && tops[j] <= x) ++j;
        if (j == tops.size()) tops.push_back(x);
        else tops[j] = x;
    }
    cout << tops.size() << '\n';
}

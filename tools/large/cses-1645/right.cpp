#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; cin >> n;
    vector<int> a(n + 1), open;
    for (int i = 1; i <= n; i++) {
        cin >> a[i];
        while (!open.empty() && a[open.back()] >= a[i]) open.pop_back();
        cout << (open.empty() ? 0 : open.back()) << ' ';
        open.push_back(i);
    }
    cout << "\n";
}

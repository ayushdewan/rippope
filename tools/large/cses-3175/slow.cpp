#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; cin >> n;
    vector<char> used(n + 1);
    vector<int> answer;
    int from = 1;
    while ((int)answer.size() < n) {
        int last = answer.empty() ? -10 : answer.back();
        int x = from;
        while (x <= n && (used[x] || abs(x - last) == 1)) x++;
        if (x <= n) {
            used[x] = 1;
            answer.push_back(x);
            from = 1;
        } else {
            if (answer.empty()) { cout << "NO SOLUTION\n"; return 0; }
            used[answer.back()] = 0;
            from = answer.back() + 1;
            answer.pop_back();
        }
    }
    for (int i = 0; i < n; i++) cout << (i ? " " : "") << answer[i];
    cout << "\n";
}

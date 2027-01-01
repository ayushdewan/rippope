// Keep every line, and look at all of them for each question.
#include <bits/stdc++.h>
using namespace std;
struct Line { long long a, b; int l, r; };
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; cin >> n;
    vector<Line> lines;
    while (n--) {
        int type; cin >> type;
        if (type == 1) { Line s; cin >> s.a >> s.b >> s.l >> s.r; lines.push_back(s); }
        else {
            int x; cin >> x;
            long long best = LLONG_MIN;
            for (const Line& s : lines) if (s.l <= x && x <= s.r) best = max(best, s.a * x + s.b);
            if (best == LLONG_MIN) cout << "NO\n";
            else cout << best << "\n";
        }
    }
}

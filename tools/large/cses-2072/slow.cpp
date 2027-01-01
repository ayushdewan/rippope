#include <iostream>
#include <string>

using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    int n, m;
    string s;
    if (!(cin >> n >> m >> s)) return 0;

    string next_s;
    next_s.reserve(n);
    for (int i = 0; i < m; ++i) {
        int a, b;
        cin >> a >> b;
        next_s.clear();
        next_s.append(s, 0, a - 1);
        next_s.append(s, b, n - b);
        next_s.append(s, a - 1, b - a + 1);
        s.swap(next_s);
    }

    cout << s << '\n';
    return 0;
}

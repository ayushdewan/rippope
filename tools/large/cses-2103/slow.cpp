// Searches the text again for every pattern, one occurrence after another.
#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    string s;
    int k;
    cin >> s >> k;
    while (k--) {
        string p;
        cin >> p;
        int count = 0;
        for (size_t at = s.find(p); at != string::npos; at = s.find(p, at + 1)) count++;
        cout << count << "\n";
    }
}

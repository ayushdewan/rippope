// Try every pair of prefix lengths.
#include <bits/stdc++.h>
using namespace std;
int main() {
    ios::sync_with_stdio(false); cin.tie(nullptr);
    int n; cin >> n;
    vector<long long> A(n + 1), B(n + 1);
    for (int i = 1; i <= n; i++) { long long v; cin >> v; A[i] = A[i - 1] + v; }
    for (int i = 1; i <= n; i++) { long long v; cin >> v; B[i] = B[i - 1] + v; }
    double best = -1;
    int p = 1, q = 1;
    for (int i = 1; i <= n; i++)
        for (int j = 1; j <= n; j++) {
            double avg = double(A[i] + B[j]) / (i + j);
            if (avg > best) best = avg, p = i, q = j;
        }
    cout << p << ' ' << q << "\n";
}

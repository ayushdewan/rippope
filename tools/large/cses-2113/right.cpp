#include <bits/stdc++.h>
using namespace std;

using cd = complex<double>;
static constexpr double PI = 3.141592653589793238462643383279502884;

void fft(vector<cd>& a, bool invert) {
    int n = (int)a.size();
    for (int i = 1, j = 0; i < n; i++) {
        int bit = n >> 1;
        for (; j & bit; bit >>= 1) j ^= bit;
        j ^= bit;
        if (i < j) swap(a[i], a[j]);
    }
    for (int len = 2; len <= n; len <<= 1) {
        double ang = 2.0 * PI / len * (invert ? -1.0 : 1.0);
        cd wlen(cos(ang), sin(ang));
        for (int i = 0; i < n; i += len) {
            cd w(1.0, 0.0);
            int half = len >> 1;
            for (int j = 0; j < half; j++) {
                cd u = a[i + j];
                cd v = a[i + j + half] * w;
                a[i + j] = u + v;
                a[i + j + half] = u - v;
                w *= wlen;
            }
        }
    }
    if (invert) {
        for (cd& x : a) x /= n;
    }
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m;
    if (!(cin >> n >> m)) return 0;
    int out_len = n + m - 1;
    int sz = 1;
    while (sz < out_len) sz <<= 1;
    vector<cd> fa(sz), fb(sz);
    for (int i = 0; i < n; i++) {
        int x;
        cin >> x;
        fa[i] = cd(x, 0.0);
    }
    for (int j = 0; j < m; j++) {
        int x;
        cin >> x;
        fb[m - 1 - j] = cd(x, 0.0);
    }
    fft(fa, false);
    fft(fb, false);
    for (int i = 0; i < sz; i++) fa[i] *= fb[i];
    fft(fa, true);
    for (int i = 0; i < out_len; i++) {
        long long val = llround(fa[i].real());
        cout << val << (i + 1 == out_len ? '\n' : ' ');
    }
    return 0;
}

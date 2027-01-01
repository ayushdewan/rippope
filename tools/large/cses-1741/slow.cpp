#include <bits/stdc++.h>
using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n;
    if (!(cin >> n)) return 0;
    vector<array<int, 4>> rects(n);
    vector<int> xs, ys;
    xs.reserve(2 * n);
    ys.reserve(2 * n);
    for (int i = 0; i < n; ++i) {
        cin >> rects[i][0] >> rects[i][1] >> rects[i][2] >> rects[i][3];
        xs.push_back(rects[i][0]);
        xs.push_back(rects[i][2]);
        ys.push_back(rects[i][1]);
        ys.push_back(rects[i][3]);
    }
    sort(xs.begin(), xs.end());
    xs.erase(unique(xs.begin(), xs.end()), xs.end());
    sort(ys.begin(), ys.end());
    ys.erase(unique(ys.begin(), ys.end()), ys.end());
    int nx = (int)xs.size() - 1;
    int ny = (int)ys.size() - 1;
    vector<vector<int>> diff(nx + 1, vector<int>(ny + 1, 0));
    for (auto &r : rects) {
        int x1 = (int)(lower_bound(xs.begin(), xs.end(), r[0]) - xs.begin());
        int x2 = (int)(lower_bound(xs.begin(), xs.end(), r[2]) - xs.begin());
        int y1 = (int)(lower_bound(ys.begin(), ys.end(), r[1]) - ys.begin());
        int y2 = (int)(lower_bound(ys.begin(), ys.end(), r[3]) - ys.begin());
        diff[x1][y1] += 1;
        diff[x2][y1] -= 1;
        diff[x1][y2] -= 1;
        diff[x2][y2] += 1;
    }
    long long area = 0;
    for (int i = 0; i < nx; ++i) {
        for (int j = 0; j < ny; ++j) {
            if (i > 0) diff[i][j] += diff[i - 1][j];
            if (j > 0) diff[i][j] += diff[i][j - 1];
            if (i > 0 && j > 0) diff[i][j] -= diff[i - 1][j - 1];
            if (diff[i][j] > 0) {
                area += 1LL * (xs[i + 1] - xs[i]) * (ys[j + 1] - ys[j]);
            }
        }
    }
    cout << area << '\n';
    return 0;
}

#include <bits/stdc++.h>
using namespace std;

struct ArrHash {
    size_t operator()(const array<int, 25>& a) const noexcept {
        uint64_t h = 0x9e3779b97f4a7c15ULL;
        for (int x : a) {
            uint64_t z = (uint64_t)(uint32_t)x + 0x9e3779b97f4a7c15ULL;
            z = (z ^ (z >> 30)) * 0xbf58476d1ce4e5b9ULL;
            z = (z ^ (z >> 27)) * 0x94d049bb133111ebULL;
            h ^= z ^ (z >> 31);
            h *= 0x100000001b3ULL;
        }
        return (size_t)h;
    }
};

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    string s;
    if (!(cin >> s)) return 0;
    int id[26];
    memset(id, -1, sizeof(id));
    int k = 0;
    for (char c : s) {
        if (id[c - 'a'] == -1) id[c - 'a'] = k++;
    }
    if (k == 1) {
        long long n = (long long)s.size();
        cout << n * (n + 1) / 2 << '\n';
        return 0;
    }
    unordered_map<array<int, 25>, long long, ArrHash> freq;
    freq.reserve(s.size() * 2 + 16);
    array<int, 25> diff{};
    freq[diff] = 1;
    long long ans = 0;
    for (char c : s) {
        int idx = id[c - 'a'];
        if (idx == 0) {
            for (int j = 0; j < k - 1; ++j) diff[j]--;
        } else {
            diff[idx - 1]++;
        }
        ans += freq[diff]++;
    }
    cout << ans << '\n';
    return 0;
}

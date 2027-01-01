#include <iostream>
#include <random>
#include <string>
#include <vector>
using namespace std;

struct Node {
    int l, r, size;
    unsigned prio;
};
Node t[200001];

// The first k letters of the tree x go to a, the others to b.
void split(int x, int k, int& a, int& b) {
    int* first = &a;
    int* rest = &b;
    while (x) {
        int left = t[t[x].l].size;
        if (left >= k) {
            t[x].size -= k;
            *rest = x;
            rest = &t[x].l;
            x = t[x].l;
        } else {
            t[x].size = k;
            k -= left + 1;
            *first = x;
            first = &t[x].r;
            x = t[x].r;
        }
    }
    *first = *rest = 0;
}

int merge(int a, int b) {
    int root = 0;
    int* place = &root;
    while (a && b) {
        if (t[a].prio > t[b].prio) {
            t[a].size += t[b].size;
            *place = a;
            place = &t[a].r;
            a = t[a].r;
        } else {
            t[b].size += t[a].size;
            *place = b;
            place = &t[b].l;
            b = t[b].l;
        }
    }
    *place = a + b;
    return root;
}

void collect(int x, const string& s, string& out) {
    if (!x) return;
    collect(t[x].l, s, out);
    out += s[x - 1];
    collect(t[x].r, s, out);
}

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);
    int n, m;
    string s;
    cin >> n >> m >> s;
    mt19937 random(1);
    int root = 0;
    for (int i = 1; i <= n; i++) {
        t[i] = {0, 0, 1, random()};
        root = merge(root, i);
    }
    while (m--) {
        int a, b, first, rest, cut, last;
        cin >> a >> b;
        split(root, a - 1, first, rest);
        split(rest, b - a + 1, cut, last);
        root = merge(merge(first, last), cut);
    }
    string out;
    collect(root, s, out);
    cout << out << '\n';
}

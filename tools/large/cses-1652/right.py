import sys
from itertools import accumulate
from operator import add

def main():
    data = sys.stdin.buffer.read().split()
    n = int(data[0])
    pref = [[0] * (n + 1)]
    for row in data[2:n + 2]:
        sums = accumulate((c == 42 for c in row), initial=0)
        pref.append(list(map(add, pref[-1], sums)))
    it = iter(map(int, data[n + 2:]))
    print("\n".join([str(pref[c][d] - pref[a - 1][d] - pref[c][b - 1] + pref[a - 1][b - 1]) for a, b, c, d in zip(it, it, it, it)]))

main()

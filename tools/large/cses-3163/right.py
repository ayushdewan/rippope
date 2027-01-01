import sys
from bisect import bisect_left, bisect_right


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n, q = data[0], data[1]
    x = data[2:n + 2]
    vals = sorted(set(x))
    m = len(vals)
    at = [[] for _ in range(n + 1)]
    rest = iter(data[n + 2:])
    for i, (a, b, c, d) in enumerate(zip(rest, rest, rest, rest)):
        low, high = bisect_left(vals, c), bisect_right(vals, d)
        at[b].append((low, high, i, 1))
        at[a - 1].append((low, high, i, -1))
    rank = {v: i + 1 for i, v in enumerate(vals)}
    tree = [0] * (m + 1)
    answer = [0] * q
    for p in range(1, n + 1):
        r = rank[x[p - 1]]
        while r <= m:
            tree[r] += 1
            r += r & -r
        for low, high, i, sign in at[p]:
            s = 0
            while high:
                s += tree[high]
                high &= high - 1
            while low:
                s -= tree[low]
                low &= low - 1
            answer[i] += sign * s
    print("\n".join(map(str, answer)))


main()

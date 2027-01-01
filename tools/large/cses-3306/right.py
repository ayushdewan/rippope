import sys
from bisect import bisect_left


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n, m = data[0], data[1]
    xs, ys = data[2::2], data[3::2]
    heights = sorted(set(ys))
    size = len(heights)
    rank = [bisect_left(heights, y) + 1 for y in ys]
    best = [1 << 40] * (n + m)
    none = -(1 << 40)
    for side in (1, -1):  # reserved sites to the left, then to the right
        order = sorted(range(n + m), key=[2 * side * x + (i >= n) for i, x in enumerate(xs)].__getitem__)
        below, above = [none] * (size + 1), [none] * (size + 1)
        for i in order:
            x, y, r = side * xs[i], ys[i], rank[i]
            if i < n:
                value, k = x + y, r
                while k <= size:
                    if below[k] < value:
                        below[k] = value
                    k += k & -k
                value, k = x - y, size + 1 - r
                while k <= size:
                    if above[k] < value:
                        above[k] = value
                    k += k & -k
            else:
                top, k = none, r
                while k:
                    if below[k] > top:
                        top = below[k]
                    k &= k - 1
                distance = x + y - top
                top, k = none, size + 1 - r
                while k:
                    if above[k] > top:
                        top = above[k]
                    k &= k - 1
                if x - y - top < distance:
                    distance = x - y - top
                if distance < best[i]:
                    best[i] = distance
    print(max(best[n:]))


main()

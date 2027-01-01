import sys
from bisect import bisect_left


def main():
    data = sys.stdin.buffer.read().split()
    n = int(data[0])
    x = int(data[1])
    strengths = list(map(int, data[2:n + 2]))
    factors = list(map(int, data[n + 2:]))

    # a Li Chao tree over the strengths that occur
    xs = sorted(set(strengths))
    size = len(xs)
    far = 4 * 10 ** 18
    slopes = [0] * (4 * size)
    starts = [far] * (4 * size)

    def add(m, b):
        node, low, high = 1, 0, size - 1
        while True:
            mid = (low + high) >> 1
            old_m = slopes[node]
            old_b = starts[node]
            left = m * xs[low] + b < old_m * xs[low] + old_b
            middle = m * xs[mid] + b < old_m * xs[mid] + old_b
            if middle:
                slopes[node] = m
                starts[node] = b
                m, b = old_m, old_b
            if low == high or b == far:
                return
            if left != middle:
                node, high = node * 2, mid
            else:
                node, low = node * 2 + 1, mid + 1

    add(x, 0)
    cost = 0
    for i in range(n):
        s = strengths[i]
        at = bisect_left(xs, s)
        node, low, high = 1, 0, size - 1
        cost = far
        while True:
            value = slopes[node] * s + starts[node]
            if value < cost:
                cost = value
            if low == high:
                break
            mid = (low + high) >> 1
            if at <= mid:
                node, high = node * 2, mid
            else:
                node, low = node * 2 + 1, mid + 1
        if i < n - 1:
            add(factors[i], cost)
    print(cost)


main()

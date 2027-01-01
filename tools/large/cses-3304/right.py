import sys
from bisect import bisect_left


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n, q = data[0], data[1]
    h = [0] + data[2:n + 2]
    starts = [[] for _ in range(n + 1)]
    ends = data[n + 3::2]
    for i, a in enumerate(data[n + 2::2]):
        starts[a].append(i)
    out = [0] * q
    stack = []  # the buildings seen from a, as negated numbers, the farthest first
    for a in range(n, 0, -1):
        height = h[a]
        while stack and h[-stack[-1]] <= height:
            stack.pop()
        stack.append(-a)
        for i in starts[a]:
            out[i] = len(stack) - bisect_left(stack, -ends[i])
    print("\n".join(map(str, out)))


main()

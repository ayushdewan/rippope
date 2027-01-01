import sys
from bisect import bisect_left


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n, q = data[0], data[1]
    x = [0] + data[2:n + 2]
    pre = [0] * (n + 1)
    for i in range(1, n + 1):
        pre[i] = pre[i - 1] + x[i]
    at = [[] for _ in range(n + 1)]
    for i, (a, b) in enumerate(zip(data[n + 2::2], data[n + 3::2])):
        at[a].append((b, i))
    ans = [0] * q
    stack = []  # minus the positions of the prefix maxima, so that it rises
    total = [0]
    for a in range(n, 0, -1):
        v = x[a]
        while stack and x[-stack[-1]] <= v:
            stack.pop()
            total.pop()
        nx = -stack[-1] if stack else n + 1
        total.append(total[-1] + v * (nx - a) - (pre[nx - 1] - pre[a - 1]))
        stack.append(-a)
        for b, i in at[a]:
            # the first of the stack at or before b
            k = bisect_left(stack, -b)
            p = -stack[k]
            ans[i] = total[-1] - total[k + 1] + x[p] * (b - p + 1) - (pre[b] - pre[p - 1])
    print("\n".join(map(str, ans)))


main()

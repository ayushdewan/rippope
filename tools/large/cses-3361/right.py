import sys
from itertools import accumulate

def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n = data[0]
    A = list(accumulate(data[1:n + 1]))
    B = list(accumulate(data[n + 1:2 * n + 1]))
    total, count = A[0] + B[0], 2
    p = q = 1
    while True:
        # the prefixes that stand highest above the best average so far
        x = [s * count - total * i for i, s in enumerate(A, 1)]
        y = [s * count - total * i for i, s in enumerate(B, 1)]
        u, v = max(x), max(y)
        if u + v <= 0:
            break
        p, q = x.index(u) + 1, y.index(v) + 1
        total, count = A[p - 1] + B[q - 1], p + q
    print(p, q)

main()

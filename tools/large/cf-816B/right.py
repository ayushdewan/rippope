import sys
from itertools import accumulate

def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n, k, q = data[:3]
    d = [0] * 200002
    end = 3 + 2 * n
    for l in data[3:end:2]:
        d[l] += 1
    for r in data[4:end:2]:
        d[r + 1] -= 1
    good = list(accumulate(1 if c >= k else 0 for c in accumulate(d)))
    print("\n".join([str(good[b] - good[a - 1]) for a, b in zip(data[end::2], data[end + 1::2])]))

main()

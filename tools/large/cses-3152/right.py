import sys
from heapq import heapify, heappop, heappushpop


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n, k = data[0], data[1]
    a = data[2:]
    k = min(k, n)
    heap = a[:k]
    heapify(heap)
    out = [heappushpop(heap, v) for v in a[k:]]
    out += [heappop(heap) for _ in range(len(heap))]
    print(" ".join(map(str, out)))


main()

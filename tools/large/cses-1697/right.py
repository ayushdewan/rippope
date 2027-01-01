import sys
from heapq import heapify, heappop, heappush


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n = data[0]
    want = data[1:n + 1]
    total = sum(want)
    if total % 2:
        print("IMPOSSIBLE")
        return
    # One number for a player: minus (games left, then label), so that the smallest has the most games left.
    heap = [-((x << 20) | i) for i, x in enumerate(want, 1) if x]
    heapify(heap)
    out = [str(total // 2)]
    add = out.append
    one, label = 1 << 20, (1 << 20) - 1
    while heap:
        top = -heappop(heap)
        d, u = top >> 20, top & label
        if len(heap) < d:
            print("IMPOSSIBLE")
            return
        later = []
        for _ in range(d):
            key = heappop(heap) + one
            add("%d %d" % (u, -key & label))
            if -key >= one:
                later.append(key)
        for key in later:
            heappush(heap, key)
    print("\n".join(out))


main()

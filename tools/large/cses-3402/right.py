import sys
from heapq import heapify, heappop, heappush


def main():
    data = sys.stdin.buffer.read().split()
    n = int(data[0])
    x = sorted(map(int, data[1:n + 1]))
    m = n - 1
    d = [0] + [b - a for a, b in zip(x, x[1:])] + [0]
    left = list(range(-1, m + 1))
    right = list(range(1, m + 3))
    gone = [False] * (m + 2)
    heap = [d[i] << 20 | i for i in range(1, m + 1)]
    heapify(heap)
    total = 0
    out = []
    want = n // 2
    while len(out) < want:
        item = heappop(heap)
        i = item & 1048575
        v = item >> 20
        if gone[i] or v != d[i]:
            continue
        total += v
        out.append(total)
        l, r = left[i], right[i]
        a, b = left[l] if l else 0, right[r] if r <= m else m + 1
        if l == 0 or r == m + 1:
            gone[i] = True
            if l:
                gone[l] = True
            if r <= m:
                gone[r] = True
            right[a] = b
            left[b] = a
        else:
            d[i] = d[l] + d[r] - v
            gone[l] = gone[r] = True
            left[i] = a
            right[a] = i
            right[i] = b
            left[b] = i
            heappush(heap, d[i] << 20 | i)
    print(" ".join(map(str, out)))


main()

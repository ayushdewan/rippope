import sys
from heapq import heappush, heappop

def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n, k = data[0], data[1]
    a = data[2:]
    vals = sorted(set(a))
    index = {v: i for i, v in enumerate(vals)}
    ids = [index[v] for v in a]
    m = len(vals)
    cnt = [0] * m
    heap = []
    out = []
    # one number for a pair: the higher count first, then the smaller value
    for i in range(n):
        u = ids[i]
        cnt[u] += 1
        heappush(heap, u - cnt[u] * m)
        if i >= k:
            v = ids[i - k]
            cnt[v] -= 1
            if cnt[v]:
                heappush(heap, v - cnt[v] * m)
        if i >= k - 1:
            while True:
                top = heap[0]
                w = top % m
                if top == w - cnt[w] * m:
                    break
                heappop(heap)
            out.append(vals[w])
    print(" ".join(map(str, out)))

main()

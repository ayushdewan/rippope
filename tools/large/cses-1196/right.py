import sys
from heapq import heappush, heappop, heapreplace

def main():
    data = iter(map(int, sys.stdin.buffer.read().split()))
    n, m, k = next(data), next(data), next(data)
    g = [[] for _ in range(n + 1)]
    for a, b, c in zip(data, data, data):
        g[a].append((b, c))
    best = [[] for _ in range(n + 1)]  # negated prices, so the dearest is on top
    visits = [0] * (n + 1)
    best[1].append(0)
    heap = [(0, 1)]
    out = []
    while heap and len(out) < k:
        d, u = heappop(heap)
        if visits[u] >= k:
            continue
        visits[u] += 1
        if u == n:
            out.append(d)
        for v, w in g[u]:
            x = d + w
            b = best[v]
            if len(b) < k:
                heappush(b, -x)
                heappush(heap, (x, v))
            elif x < -b[0]:
                heapreplace(b, -x)
                heappush(heap, (x, v))
    print(*out)

main()

import sys
from heapq import heappush, heappop

def dijkstra(n, source, g):
    dist = [1 << 62] * (n + 1)
    dist[source] = 0
    heap = [(0, source)]
    while heap:
        d, u = heappop(heap)
        if d != dist[u]:
            continue
        for v, w in g[u]:
            x = d + w
            if x < dist[v]:
                dist[v] = x
                heappush(heap, (x, v))
    return dist

def main():
    data = iter(map(int, sys.stdin.buffer.read().split()))
    n, m = next(data), next(data)
    g = [[] for _ in range(n + 1)]
    back = [[] for _ in range(n + 1)]
    for a, b, c in zip(data, data, data):
        g[a].append((b, c))
        back[b].append((a, c))
    d1 = dijkstra(n, 1, g)
    dn = dijkstra(n, n, back)
    best = d1[n]
    nodes = [u for u in range(1, n + 1) if d1[u] + dn[u] == best]
    nodes.sort(key=d1.__getitem__)
    pos = [-1] * (n + 1)
    for i, u in enumerate(nodes):
        pos[u] = i
    out = []
    reach = 0
    for i, u in enumerate(nodes):
        if reach <= i:
            out.append(u)
        for v, w in g[u]:
            if pos[v] > reach and d1[u] + w + dn[v] == best:
                reach = pos[v]
    out.sort()
    print(len(out))
    print(" ".join(map(str, out)))

main()

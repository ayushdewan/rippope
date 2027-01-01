import sys


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n = data[0]
    adj = [[] for _ in range(n + 1)]
    pairs = iter(data[1:])
    for a, b in zip(pairs, pairs):
        adj[a].append(b)
        adj[b].append(a)

    parent = [0] * (n + 1)
    order = [1]
    for u in order:
        p = parent[u]
        for v in adj[u]:
            if v != p:
                parent[v] = u
                order.append(v)
    size = [1] * (n + 1)
    heavy = [0] * (n + 1)
    for u in reversed(order):
        s = size[u]
        p = parent[u]
        size[p] += s
        if s > heavy[p]:
            heavy[p] = s
    for u in range(1, n + 1):
        if heavy[u] <= n // 2 and n - size[u] <= n // 2:
            print(u)
            return


main()

import sys


def main():
    data = iter(map(int, sys.stdin.buffer.read().split()))
    n = next(data)
    q = next(data)
    adj = [[] for _ in range(n + 1)]
    for _ in range(n - 1):
        a = next(data)
        b = next(data)
        adj[a].append(b)
        adj[b].append(a)
    parent = [0] * (n + 1)
    order = [1]
    for u in order:
        for v in adj[u]:
            if v != parent[u]:
                parent[v] = u
                order.append(v)
    depth = [0] * (n + 1)
    size = [1] * (n + 1)
    heavy = [0] * (n + 1)
    for u in order[1:]:
        depth[u] = depth[parent[u]] + 1
    for u in reversed(order[1:]):
        p = parent[u]
        size[p] += size[u]
        if not heavy[p] or size[u] > size[heavy[p]]:
            heavy[p] = u
    head = [0] * (n + 1)
    for u in order:
        if not head[u]:
            head[u] = u
        if heavy[u]:
            head[heavy[u]] = head[u]
    out = []
    for _ in range(q):
        a = next(data)
        b = next(data)
        total = depth[a] + depth[b]
        while head[a] != head[b]:
            if depth[head[a]] < depth[head[b]]:
                b = parent[head[b]]
            else:
                a = parent[head[a]]
        out.append(total - 2 * min(depth[a], depth[b]))
    print("\n".join(map(str, out)))

main()

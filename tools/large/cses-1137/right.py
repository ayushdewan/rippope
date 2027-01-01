import sys


def main():
    data = iter(map(int, sys.stdin.buffer.read().split()))
    n = next(data)
    q = next(data)
    val = [0] + [next(data) for _ in range(n)]
    adj = [[] for _ in range(n + 1)]
    for _ in range(n - 1):
        a = next(data)
        b = next(data)
        adj[a].append(b)
        adj[b].append(a)
    parent = [0] * (n + 1)
    pos = [0] * (n + 1)
    order = []
    stack = [1]
    while stack:
        u = stack.pop()
        order.append(u)
        pos[u] = len(order)
        for v in adj[u]:
            if v != parent[u]:
                parent[v] = u
                stack.append(v)
    size = [1] * (n + 1)
    for u in reversed(order[1:]):
        size[parent[u]] += size[u]
    tree = [0] * (n + 1)
    for i, u in enumerate(order, 1):
        tree[i] += val[u]
        j = i + (i & -i)
        if j <= n:
            tree[j] += tree[i]
    out = []
    for _ in range(q):
        kind = next(data)
        s = next(data)
        if kind == 1:
            x = next(data)
            d = x - val[s]
            val[s] = x
            i = pos[s]
            while i <= n:
                tree[i] += d
                i += i & -i
        else:
            total = 0
            i = pos[s] + size[s] - 1
            while i:
                total += tree[i]
                i &= i - 1
            i = pos[s] - 1
            while i:
                total -= tree[i]
                i &= i - 1
            out.append(total)
    print("\n".join(map(str, out)))

main()

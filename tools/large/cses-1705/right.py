import sys


def main():
    data = iter(map(int, sys.stdin.buffer.read().split()))
    n, m, q = next(data), next(data), next(data)
    adj = [[] for _ in range(n + 1)]
    for _ in range(m):
        a, b = next(data), next(data)
        if a != b:
            adj[a].append(b)
            adj[b].append(a)
    # Block-cut tree: cities 1..n, one more node for each block.
    tin = [0] * (n + 1)
    low = [0] * (n + 1)
    tree = [[] for _ in range(2 * n + 1)]
    tin[1] = low[1] = timer = 1
    stack = [1]
    calls = [(1, iter(adj[1]))]
    tot = n
    while calls:
        u, rest = calls[-1]
        for v in rest:
            if not tin[v]:
                timer += 1
                tin[v] = low[v] = timer
                stack.append(v)
                calls.append((v, iter(adj[v])))
                break
            if tin[v] < low[u]:
                low[u] = tin[v]
        else:
            calls.pop()
            if calls:
                p = calls[-1][0]
                if low[u] < low[p]:
                    low[p] = low[u]
                if low[u] >= tin[p]:
                    tot += 1
                    tree[p].append(tot)
                    while True:
                        x = stack.pop()
                        tree[tot].append(x)
                        if x == u:
                            break
    # Heavy-light decomposition of that tree.
    par = [0] * (tot + 1)
    depth = [0] * (tot + 1)
    order = [1]
    for u in order:
        for v in tree[u]:
            par[v] = u
            depth[v] = depth[u] + 1
            order.append(v)
    size = [1] * (tot + 1)
    heavy = [0] * (tot + 1)
    for u in reversed(order[1:]):
        p = par[u]
        size[p] += size[u]
        if not heavy[p] or size[u] > size[heavy[p]]:
            heavy[p] = u
    head = [1] * (tot + 1)
    tin = [0] * (tot + 1)
    todo = [1]
    timer = 0
    while todo:
        top = u = todo.pop()
        while u:
            head[u] = top
            tin[u] = timer
            timer += 1
            h = heavy[u]
            for v in tree[u]:
                if v != h:
                    todo.append(v)
            u = h
    out = []
    for a, b, c in zip(data, data, data):
        if a == c or b == c:
            out.append("NO")
            continue
        x, y = a, b
        while head[x] != head[y]:
            if depth[head[x]] > depth[head[y]]:
                x = par[head[x]]
            else:
                y = par[head[y]]
        top = x if depth[x] < depth[y] else y
        first = tin[c]
        last = first + size[c]
        if first <= tin[top] < last and c != top:
            out.append("YES")
        elif depth[c] >= depth[top] and first >= tin[top] and first < tin[top] + size[top] and (first <= tin[a] < last or first <= tin[b] < last):
            out.append("NO")
        else:
            out.append("YES")
    print("\n".join(out))


main()

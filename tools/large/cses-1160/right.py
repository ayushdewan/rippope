import sys

def main():
    data = iter(map(int, sys.stdin.buffer.read().split()))
    n, q = next(data), next(data)
    t = [0] + [next(data) for _ in range(n)]
    indeg = [0] * (n + 1)
    for v in t[1:]:
        indeg[v] += 1
    order = [i for i in range(1, n + 1) if not indeg[i]]
    for u in order:
        v = t[u]
        indeg[v] -= 1
        if not indeg[v]:
            order.append(v)
    on_cycle = [True] * (n + 1)
    for u in order:
        on_cycle[u] = False
    comp = [-1] * (n + 1)
    pos = [0] * (n + 1)
    root = [0] * (n + 1)
    depth = [0] * (n + 1)
    length = []
    children = [[] for _ in range(n + 1)]
    for i in range(1, n + 1):
        if not on_cycle[i]:
            children[t[i]].append(i)
        elif comp[i] < 0:
            c, cur, k = len(length), i, 0
            while comp[cur] < 0:
                comp[cur] = c
                pos[cur] = k
                k += 1
                cur = t[cur]
            length.append(k)
    tin = [0] * (n + 1)
    size = [1] * (n + 1)
    walk = []
    for i in range(1, n + 1):
        if on_cycle[i]:
            root[i] = i
            stack = [i]
            while stack:
                u = stack.pop()
                tin[u] = len(walk)
                walk.append(u)
                for v in children[u]:
                    comp[v] = comp[i]
                    root[v] = i
                    depth[v] = depth[u] + 1
                    stack.append(v)
    for u in reversed(walk):
        if not on_cycle[u]:
            size[t[u]] += size[u]
    out = []
    for _ in range(q):
        a, b = next(data), next(data)
        if comp[a] != comp[b]:
            out.append(-1)
        elif depth[b]:
            if tin[b] <= tin[a] < tin[b] + size[b]:
                out.append(depth[a] - depth[b])
            else:
                out.append(-1)
        else:
            out.append(depth[a] + (pos[b] - pos[root[a]]) % length[comp[a]])
    print("\n".join(map(str, out)))

main()

import sys


def main():
    data = sys.stdin.buffer.read().split()
    n, q = int(data[0]), int(data[1])
    val = [0] + [int(x) for x in data[2:n + 2]]
    adj = [[] for _ in range(n + 1)]
    at = n + 2
    for _ in range(n - 1):
        a, b = int(data[at]), int(data[at + 1])
        at += 2
        adj[a].append(b)
        adj[b].append(a)
    par = [0] * (n + 1)
    dep = [0] * (n + 1)
    order = [1]
    for u in order:
        for v in adj[u]:
            if v != par[u]:
                par[v] = u
                dep[v] = dep[u] + 1
                order.append(v)
    size = [1] * (n + 1)
    heavy = [0] * (n + 1)
    for u in reversed(order):
        p = par[u]
        if p:
            size[p] += size[u]
            if not heavy[p] or size[u] > size[heavy[p]]:
                heavy[p] = u
    head = [0] * (n + 1)
    pos = [0] * (n + 1)
    stack = [1]
    count = 0
    while stack:
        u = h = stack.pop()
        while u:
            head[u] = h
            pos[u] = count
            count += 1
            for v in adj[u]:
                if v != par[u] and v != heavy[u]:
                    stack.append(v)
            u = heavy[u]
    base = 1
    while base < n:
        base *= 2
    seg = [0] * (2 * base)
    for u in range(1, n + 1):
        seg[base + pos[u]] = val[u]
    for i in range(base - 1, 0, -1):
        seg[i] = max(seg[2 * i], seg[2 * i + 1])

    def largest(l, r):
        best = 0
        l += base
        r += base + 1
        while l < r:
            if l & 1:
                if seg[l] > best:
                    best = seg[l]
                l += 1
            if r & 1:
                r -= 1
                if seg[r] > best:
                    best = seg[r]
            l >>= 1
            r >>= 1
        return best

    out = []
    for _ in range(q):
        kind, a, b = data[at], int(data[at + 1]), int(data[at + 2])
        at += 3
        if kind == b"1":
            i = base + pos[a]
            seg[i] = b
            i >>= 1
            while i:
                x, y = seg[2 * i], seg[2 * i + 1]
                seg[i] = x if x > y else y
                i >>= 1
        else:
            best = 0
            while head[a] != head[b]:
                if dep[head[a]] < dep[head[b]]:
                    a, b = b, a
                best = max(best, largest(pos[head[a]], pos[a]))
                a = par[head[a]]
            if dep[a] > dep[b]:
                a, b = b, a
            out.append(max(best, largest(pos[a], pos[b])))
    print(" ".join(map(str, out)))


main()

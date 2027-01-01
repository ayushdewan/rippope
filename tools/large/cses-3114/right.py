import sys


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n, q = data[0], data[1]
    g = [[] for _ in range(n + 1)]
    at = 2 + n
    for a, b in zip(data[at:at + 2 * n - 2:2], data[at + 1:at + 2 * n - 2:2]):
        g[a].append(b)
        g[b].append(a)
    at += 2 * n - 2
    near = [-1] * (n + 1)
    todo = []
    for i in range(1, n + 1):
        if data[i + 1]:
            near[i] = 0
            todo.append(i)
    for u in todo:
        for v in g[u]:
            if near[v] < 0:
                near[v] = near[u] + 1
                todo.append(v)
    par = [0] * (n + 1)
    dep = [0] * (n + 1)
    order = [1]
    for u in order:
        for v in g[u]:
            if v != par[u]:
                par[v] = u
                dep[v] = dep[u] + 1
                order.append(v)
    size = [1] * (n + 1)
    heavy = [0] * (n + 1)
    size[0] = 0
    for u in order[:0:-1]:
        p = par[u]
        size[p] += size[u]
        if size[u] > size[heavy[p]]:
            heavy[p] = u
    head = [0] * (n + 1)
    pos = [0] * (n + 1)
    line = []
    for u in order:
        if heavy[par[u]] != u:
            v = u
            while v:
                head[v] = u
                pos[v] = len(line)
                line.append(near[v])
                v = heavy[v]
    table = [line]
    step = 1
    while 2 * step <= n:
        row = table[-1]
        table.append(list(map(min, row[:-step], row[step:])))
        step *= 2

    out = []
    for a, b in zip(data[at::2], data[at + 1::2]):
        length = dep[a] + dep[b]
        best = n
        while True:
            x, y = head[a], head[b]
            if x == y:
                break
            if dep[x] < dep[y]:
                a, b, x = b, a, y
            left, right = pos[x], pos[a] + 1
            k = (right - left).bit_length() - 1
            row = table[k]
            m = row[left]
            if m < best:
                best = m
            m = row[right - (1 << k)]
            if m < best:
                best = m
            a = par[x]
        if dep[a] > dep[b]:
            a, b = b, a
        left, right = pos[a], pos[b] + 1
        k = (right - left).bit_length() - 1
        row = table[k]
        m = row[left]
        if m < best:
            best = m
        m = row[right - (1 << k)]
        if m < best:
            best = m
        out.append(length - 2 * dep[a] + 2 * best)
    print("\n".join(map(str, out)))


main()

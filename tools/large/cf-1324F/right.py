import sys

def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n = data[0]
    best = [0] + [1 if x else -1 for x in data[1:n + 1]]
    g = [[] for _ in range(n + 1)]
    for i in range(n + 1, 3 * n - 1, 2):
        u, v = data[i], data[i + 1]
        g[u].append(v)
        g[v].append(u)
    par = [0] * (n + 1)
    order = [1]
    for u in order:
        for v in g[u]:
            if v != par[u]:
                par[v] = u
                order.append(v)
    for u in reversed(order):
        if best[u] > 0:
            best[par[u]] += best[u]
    res = best[:]
    for u in order[1:]:
        b = best[u]
        up = res[par[u]] - (b if b > 0 else 0)
        res[u] = b + (up if up > 0 else 0)
    print(*res[1:])

main()

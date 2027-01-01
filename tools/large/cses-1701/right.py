import sys

def main():
    data = iter(map(int, sys.stdin.buffer.read().split()))
    out = []
    for _ in range(next(data)):
        n = next(data)
        ids = {}
        trees = []
        for _t in range(2):
            adj = [[] for _ in range(n + 1)]
            for _e in range(n - 1):
                a = next(data)
                b = next(data)
                adj[a].append(b)
                adj[b].append(a)
            trees.append(adj)

        def walk(adj, root):
            par = [0] * (n + 1)
            order = [root]
            for u in order:
                p = par[u]
                for v in adj[u]:
                    if v != p:
                        par[v] = u
                        order.append(v)
            return order, par

        def centres(adj):
            order, par = walk(adj, 1)
            size = [1] * (n + 1)
            heavy = [0] * (n + 1)
            found = []
            for u in reversed(order):
                s = size[u]
                if heavy[u] <= n // 2 and n - s <= n // 2:
                    found.append(u)
                p = par[u]
                size[p] += s
                if s > heavy[p]:
                    heavy[p] = s
            return found

        def shape(adj, root):
            order, par = walk(adj, root)
            kids = [[] for _ in range(n + 1)]
            for u in reversed(order):
                k = kids[u]
                if len(k) > 1:
                    k.sort()
                key = tuple(k)
                i = ids.get(key)
                if i is None:
                    i = ids[key] = len(ids)
                kids[par[u]].append(i)
            return kids[0][0]

        first, second = centres(trees[0]), centres(trees[1])
        same = False
        if len(first) == len(second):
            want = shape(trees[0], first[0])
            same = any(shape(trees[1], r) == want for r in second)
        out.append("YES" if same else "NO")
    print("\n".join(out))

main()

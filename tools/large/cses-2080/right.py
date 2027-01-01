import sys


def main():
    data = iter(map(int, sys.stdin.buffer.read().split()))
    n = next(data)
    k = next(data)
    if k >= n:
        print(0)
        return
    near = [[] for _ in range(n + 1)]
    for a, b in zip(data, data):
        near[a].append(b)
        near[b].append(a)

    parent = [0] * (n + 1)
    order = [1]
    for u in order:
        for v in near[u]:
            if v != parent[u]:
                parent[v] = u
                order.append(v)

    # depths[u][-1 - d] is the number of nodes d edges below u
    depths = [None] * (n + 1)
    found = 0
    for u in reversed(order):
        mine = None
        for c in near[u]:
            if c == parent[u]:
                continue
            other = depths[c]
            depths[c] = None
            other.append(0)
            if mine is None:
                mine = other
                mine[-1] = 1
                if k < len(mine):
                    found += mine[-1 - k]
                continue
            if len(mine) < len(other):
                mine, other = other, mine
            long, short = len(mine), len(other)
            for d in range(max(0, k - long + 1), min(short, k + 1)):
                found += other[-1 - d] * mine[-1 - (k - d)]
            for i in range(1, short + 1):
                mine[-i] += other[-i]
        depths[u] = mine if mine is not None else [1]
    print(found)


main()

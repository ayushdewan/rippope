import sys


def main():
    data = iter(map(int, sys.stdin.buffer.read().split()))
    n = next(data)
    color = [0] + [next(data) for _ in range(n)]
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
    # Small to large: the smaller set of colors is poured into the larger one.
    sets = [None] * (n + 1)
    answer = [0] * (n + 1)
    for u in reversed(order):
        mine = sets[u]
        if mine is None:
            mine = {color[u]}
        else:
            mine.add(color[u])
        answer[u] = len(mine)
        p = parent[u]
        if p:
            other = sets[p]
            if other is None:
                sets[p] = mine
            else:
                if len(other) < len(mine):
                    other, mine = mine, other
                other |= mine
                sets[p] = other
        sets[u] = None
    print(" ".join(map(str, answer[1:])))

main()

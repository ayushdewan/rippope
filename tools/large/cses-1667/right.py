import sys


def main():
    data = iter(map(int, sys.stdin.buffer.read().split()))
    n, m = next(data), next(data)
    g = [[] for _ in range(n + 1)]
    for a, b in zip(data, data):
        g[a].append(b)
        g[b].append(a)
    parent = [-1] * (n + 1)
    parent[1] = 0
    queue = [1]
    for u in queue:
        for v in g[u]:
            if parent[v] < 0:
                parent[v] = u
                queue.append(v)
    if parent[n] < 0:
        print("IMPOSSIBLE")
        return
    path = []
    u = n
    while u:
        path.append(u)
        u = parent[u]
    print(len(path))
    print(*path[::-1])


main()

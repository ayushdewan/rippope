import sys


def main():
    data = iter(map(int, sys.stdin.buffer.read().split()))
    n = next(data)
    adj = [[] for _ in range(n + 1)]
    for _ in range(n - 1):
        a = next(data)
        b = next(data)
        adj[a].append(b)
        adj[b].append(a)

    def bfs(start):
        dist = [-1] * (n + 1)
        dist[start] = 0
        order = [start]
        for u in order:
            d = dist[u] + 1
            for v in adj[u]:
                if dist[v] < 0:
                    dist[v] = d
                    order.append(v)
        return order[-1], dist

    u, _ = bfs(1)
    v, _ = bfs(u)
    w, from_v = bfs(v)
    _, from_w = bfs(w)
    print(" ".join(map(str, map(max, from_v[1:], from_w[1:]))))

main()

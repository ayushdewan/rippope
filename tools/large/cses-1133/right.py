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
    parent = [0] * (n + 1)
    order = [1]
    for u in order:
        for v in adj[u]:
            if v != parent[u]:
                parent[v] = u
                order.append(v)
    size = [1] * (n + 1)
    total = 0
    for u in reversed(order[1:]):
        size[parent[u]] += size[u]
        total += size[u]
    answer = [0] * (n + 1)
    answer[1] = total
    for u in order[1:]:
        answer[u] = answer[parent[u]] + n - 2 * size[u]
    print(" ".join(map(str, answer[1:])))

main()

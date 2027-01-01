import sys


def main():
    d = sys.stdin.buffer.read().split()
    n = int(d[0])
    adj = [[] for _ in range(n + 1)]
    it = map(int, d[1:])
    for a, b in zip(it, it):
        adj[a].append(b)
        adj[b].append(a)
    parent = [0] * (n + 1)
    order = [1]
    for u in order:
        for v in adj[u]:
            if v != parent[u]:
                parent[v] = u
                order.append(v)
    used = bytearray(n + 1)
    ans = 0
    for u in order[:0:-1]:
        p = parent[u]
        if not used[u] and not used[p]:
            used[u] = used[p] = 1
            ans += 1
    print(ans)


main()

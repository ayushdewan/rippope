import sys


def reached(g, n):
    seen = [False] * (n + 1)
    seen[1] = True
    queue = [1]
    for u in queue:
        for v in g[u]:
            if not seen[v]:
                seen[v] = True
                queue.append(v)
    return seen


def main():
    data = iter(map(int, sys.stdin.buffer.read().split()))
    n, m = next(data), next(data)
    g = [[] for _ in range(n + 1)]
    back = [[] for _ in range(n + 1)]
    for a, b in zip(data, data):
        g[a].append(b)
        back[b].append(a)
    seen = reached(g, n)
    for i in range(1, n + 1):
        if not seen[i]:
            print("NO\n1", i)
            return
    seen = reached(back, n)
    for i in range(1, n + 1):
        if not seen[i]:
            print("NO")
            print(i, 1)
            return
    print("YES")


main()

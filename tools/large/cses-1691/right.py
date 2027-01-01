import sys


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n, m = data[0], data[1]
    g = [[] for _ in range(n + 1)]
    for i in range(m):
        a = data[2 * i + 2]
        b = data[2 * i + 3]
        g[a].append((b, i))
        g[b].append((a, i))
    if any(len(x) % 2 for x in g):
        print("IMPOSSIBLE")
        return
    used = bytearray(m)
    stack = [1]
    tour = []
    while stack:
        edges = g[stack[-1]]
        while edges:
            v, i = edges.pop()
            if not used[i]:
                used[i] = 1
                stack.append(v)
                break
        else:
            tour.append(stack.pop())
    if len(tour) != m + 1:
        print("IMPOSSIBLE")
        return
    print(*tour)


main()

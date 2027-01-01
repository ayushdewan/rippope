import sys


def main():
    data = iter(map(int, sys.stdin.buffer.read().split()))
    n, m = next(data), next(data)
    g = [[] for _ in range(n + 1)]
    for a, b in zip(data, data):
        g[a].append(b)
    color = [0] * (n + 1)
    for start in range(1, n + 1):
        if color[start]:
            continue
        color[start] = 1
        path = [start]
        stack = [iter(g[start])]
        while stack:
            for v in stack[-1]:
                if not color[v]:
                    color[v] = 1
                    path.append(v)
                    stack.append(iter(g[v]))
                    break
                if color[v] == 1:
                    cycle = path[path.index(v):] + [v]
                    print(len(cycle))
                    print(*cycle)
                    return
            else:
                stack.pop()
                color[path.pop()] = 2
    print("IMPOSSIBLE")


main()

import sys


def main():
    data = iter(map(int, sys.stdin.buffer.read().split()))
    n, m = next(data), next(data)
    g = [[] for _ in range(n + 1)]
    back = [[] for _ in range(n + 1)]
    for a, b in zip(data, data):
        g[a].append(b)
        back[b].append(a)
    seen = [False] * (n + 1)
    order = []
    for s in range(1, n + 1):
        if seen[s]:
            continue
        seen[s] = True
        path = [s]
        stack = [iter(g[s])]
        while stack:
            for v in stack[-1]:
                if not seen[v]:
                    seen[v] = True
                    path.append(v)
                    stack.append(iter(g[v]))
                    break
            else:
                stack.pop()
                order.append(path.pop())
    comp = [0] * (n + 1)
    k = 0
    for s in reversed(order):
        if comp[s]:
            continue
        k += 1
        comp[s] = k
        todo = [s]
        while todo:
            for v in back[todo.pop()]:
                if not comp[v]:
                    comp[v] = k
                    todo.append(v)
    print(k)
    print(*comp[1:])


main()

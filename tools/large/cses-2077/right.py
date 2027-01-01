import sys


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n = data[0]
    adj = [[] for _ in range(n + 1)]
    pairs = iter(data[2:])
    for a, b in zip(pairs, pairs):
        adj[a].append(b)
        adj[b].append(a)

    tin, low, parent = [0] * (n + 1), [0] * (n + 1), [0] * (n + 1)
    necessary = [False] * (n + 1)
    tin[1] = low[1] = timer = 1
    children = 0
    stack = [(1, iter(adj[1]))]
    while stack:
        u, rest = stack[-1]
        p = parent[u]
        for v in rest:
            t = tin[v]
            if not t:
                timer += 1
                tin[v] = low[v] = timer
                parent[v] = u
                stack.append((v, iter(adj[v])))
                break
            if t < low[u] and v != p:
                low[u] = t
        else:
            stack.pop()
            if p:
                if low[u] < low[p]:
                    low[p] = low[u]
                if p == 1:
                    children += 1
                elif low[u] >= tin[p]:
                    necessary[p] = True
    necessary[1] = children > 1
    found = [u for u in range(1, n + 1) if necessary[u]]
    print(len(found))
    if found:
        print(*found)


main()

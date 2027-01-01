import sys

def main():
    data = iter(map(int, sys.stdin.buffer.read().split()))
    n, m, k = next(data), next(data), next(data)
    shops = [next(data) for _ in range(k)]
    adj = [[] for _ in range(n + 1)]
    for _ in range(m):
        a = next(data)
        b = next(data)
        adj[a].append(b)
        adj[b].append(a)
    first = [0] * (n + 1)
    second = [0] * (n + 1)
    d1 = [-1] * (n + 1)
    d2 = [-1] * (n + 1)
    level = []
    for s in shops:
        first[s] = s
        d1[s] = 0
        level.append((s, s))
    d = 0
    while level:
        d += 1
        further = []
        for u, src in level:
            for v in adj[u]:
                if not first[v]:
                    first[v] = src
                    d1[v] = d
                    further.append((v, src))
                elif not second[v] and first[v] != src:
                    second[v] = src
                    d2[v] = d
                    further.append((v, src))
        level = further
    out = []
    for i in range(1, n + 1):
        if first[i] and first[i] != i:
            out.append(d1[i])
        else:
            out.append(d2[i])
    print(" ".join(map(str, out)))

main()

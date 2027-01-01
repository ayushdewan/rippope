import sys

def main():
    data = iter(map(int, sys.stdin.buffer.read().split()))
    n, m, q = next(data), next(data), next(data)
    adj = [[] for _ in range(n + 1)]
    for _ in range(m):
        a = next(data)
        adj[a].append(next(data))

    # Tarjan without recursion: components are numbered so that every edge goes to a smaller or equal number.
    order = [0] * (n + 1)
    low = [0] * (n + 1)
    comp = [-1] * (n + 1)
    stack = []
    timer = count = 0
    for start in range(1, n + 1):
        if order[start]:
            continue
        timer += 1
        order[start] = low[start] = timer
        stack.append(start)
        calls = [(start, iter(adj[start]))]
        while calls:
            u, rest = calls[-1]
            for v in rest:
                if not order[v]:
                    timer += 1
                    order[v] = low[v] = timer
                    stack.append(v)
                    calls.append((v, iter(adj[v])))
                    break
                if comp[v] < 0 and order[v] < low[u]:
                    low[u] = order[v]
            else:
                calls.pop()
                if calls:
                    p = calls[-1][0]
                    if low[u] < low[p]:
                        low[p] = low[u]
                if low[u] == order[u]:
                    while True:
                        x = stack.pop()
                        comp[x] = count
                        if x == u:
                            break
                    count += 1

    dag = [[] for _ in range(count)]
    for u in range(1, n + 1):
        c = comp[u]
        for v in adj[u]:
            if comp[v] != c:
                dag[c].append(comp[v])

    size = 4096
    blocks = [[] for _ in range(count // size + 1)]
    for i in range(q):
        a, b = comp[next(data)], comp[next(data)]
        blocks[b // size].append((a, b % size, i))

    answer = ["NO"] * q
    for block, asked in enumerate(blocks):
        if not asked:
            continue
        low_end = block * size
        reach = [0] * count
        for c in range(low_end, count):
            bits = 1 << (c - low_end) if c < low_end + size else 0
            for d in dag[c]:
                bits |= reach[d]
            reach[c] = bits
        for a, bit, i in asked:
            if reach[a] >> bit & 1:
                answer[i] = "YES"
    print("\n".join(answer))

main()

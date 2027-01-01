import sys

def main():
    data = sys.stdin.buffer.read().split()
    text, patterns = data[0], data[2:]
    nxt = [{}]
    ends = []
    for pattern in patterns:
        u = 0
        for c in pattern:
            v = nxt[u].get(c)
            if v is None:
                v = len(nxt)
                nxt[u][c] = v
                nxt.append({})
            u = v
        ends.append(u)
    fail = [0] * len(nxt)
    order = [0]
    for u in order:
        for c, v in nxt[u].items():
            order.append(v)
            if u:
                f = fail[u]
                while f and c not in nxt[f]:
                    f = fail[f]
                fail[v] = nxt[f].get(c, 0)
    never = len(text) + 1
    first = [never] * len(nxt)
    u = 0
    for i, c in enumerate(text, 1):
        while u and c not in nxt[u]:
            u = fail[u]
        u = nxt[u].get(c, 0)
        if first[u] == never:
            first[u] = i
    for u in reversed(order):
        f = fail[u]
        if first[u] < first[f]:
            first[f] = first[u]
    print("\n".join(str(-1 if first[u] == never else first[u] - len(p) + 1) for u, p in zip(ends, patterns)))

main()

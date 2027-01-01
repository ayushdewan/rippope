import sys


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n, m, q = data[0], data[1], data[2]
    end = 3 + 3 * m
    a, b, w = data[3:end:3], data[4:end:3], data[5:end:3]
    asked = []
    at = end
    for i in range(q):
        k = data[at]
        for e in data[at + 1:at + 1 + k]:
            asked.append((w[e - 1], i, e - 1))
        at += k + 1
    asked.sort()
    order = sorted(range(m), key=w.__getitem__)
    par = list(range(n + 1))
    size = [1] * (n + 1)
    ok = ["YES"] * q
    joined = []
    nxt = 0
    before = None
    for weight, s, e in asked:
        if (weight, s) != before:
            for x in reversed(joined):  # take back the edges of the set before
                size[par[x]] -= size[x]
                par[x] = x
            joined.clear()
            while nxt < m and w[order[nxt]] < weight:
                i = order[nxt]
                x, y = a[i], b[i]
                while par[x] != x:
                    x = par[x]
                while par[y] != y:
                    y = par[y]
                if x != y:
                    if size[x] < size[y]:
                        x, y = y, x
                    par[y] = x
                    size[x] += size[y]
                nxt += 1
            before = (weight, s)
        x, y = a[e], b[e]
        while par[x] != x:
            x = par[x]
        while par[y] != y:
            y = par[y]
        if x == y:
            ok[s] = "NO"
        else:
            if size[x] < size[y]:
                x, y = y, x
            par[y] = x
            size[x] += size[y]
            joined.append(y)
    print("\n".join(ok))


main()

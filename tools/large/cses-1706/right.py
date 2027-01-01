import sys


def main():
    data = iter(map(int, sys.stdin.buffer.read().split()))
    n, m = next(data), next(data)
    par = list(range(n + 1))
    for a, b in zip(data, data):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        while par[b] != b:
            par[b] = par[par[b]]
            b = par[b]
        if a != b:
            par[a] = b
    size = [0] * (n + 1)
    for x in range(1, n + 1):
        while par[x] != x:
            par[x] = par[par[x]]
            x = par[x]
        size[x] += 1
    cnt = [0] * (n + 1)
    for s in size:
        if s:
            cnt[s] += 1
    can = 1
    for s in range(1, n + 1):
        c, p = cnt[s], 1
        while c > 0:
            take = min(p, c)
            c -= take
            p *= 2
            can |= can << (take * s)
    print(bin(can >> 1)[2:][::-1].ljust(n, "0")[:n])


main()

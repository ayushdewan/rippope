import sys

def main():
    data = iter(map(int, sys.stdin.buffer.read().split()))
    n, m, q = next(data), next(data), next(data)
    par, size, when = list(range(n + 1)), [1] * (n + 1), [0] * (n + 1)
    for day in range(1, m + 1):
        a, b = next(data), next(data)
        while par[a] != a:
            a = par[a]
        while par[b] != b:
            b = par[b]
        if a == b:
            continue
        if size[a] < size[b]:
            a, b = b, a
        par[b] = a
        size[a] += size[b]
        when[b] = day
    out = []
    for _ in range(q):
        a, b = next(data), next(data)
        ans = 0
        while a != b:
            if par[b] == b or (par[a] != a and when[a] < when[b]):
                if par[a] == a:
                    ans = -1
                    break
                if when[a] > ans:
                    ans = when[a]
                a = par[a]
            else:
                if when[b] > ans:
                    ans = when[b]
                b = par[b]
        out.append(ans)
    print("\n".join(map(str, out)))

main()

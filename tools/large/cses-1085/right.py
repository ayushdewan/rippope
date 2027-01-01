import sys


def main():
    d = sys.stdin.buffer.read().split()
    k = int(d[1])
    x = list(map(int, d[2:]))
    lo, hi = max(x), sum(x)
    while lo < hi:
        cap = (lo + hi) // 2
        parts, cur = 1, 0
        for v in x:
            cur += v
            if cur > cap:
                parts += 1
                cur = v
        if parts <= k:
            hi = cap
        else:
            lo = cap + 1
    print(lo)


main()

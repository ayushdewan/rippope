import sys


def main():
    d = sys.stdin.buffer.read().split()
    n, m = int(d[0]), int(d[1])
    h = sorted(map(int, d[2:2 + n]))
    # prev[i]: a path to the last unsold ticket before position i (0 means none)
    prev = list(range(n + 1))
    from bisect import bisect_right
    out = []
    for t in map(int, d[2 + n:2 + n + m]):
        i = bisect_right(h, t)
        while prev[i] != i:
            prev[i] = prev[prev[i]]
            i = prev[i]
        if i:
            out.append(h[i - 1])
            prev[i] = i - 1
        else:
            out.append(-1)
    print("\n".join(map(str, out)))


main()

import sys


def main():
    data = sys.stdin.buffer.read().split()
    n = int(data[0])
    size = 1
    while size < n:
        size *= 2
    total = [0] * (2 * size)
    low = [0] * (2 * size)    # smallest sum of an end of the range, the empty one included
    high = [0] * (2 * size)
    out = []
    for c, s in zip(data[1::2], data[2::2]):
        x = size + int(c) - 1
        v = 1 if s == b"1" else -1
        total[x] = v
        low[x] = v if v < 0 else 0
        high[x] = v if v > 0 else 0
        x >>= 1
        while x:
            a = 2 * x
            b = a + 1
            t = total[b]
            total[x] = total[a] + t
            u = t + low[a]
            w = low[b]
            low[x] = u if u < w else w
            u = t + high[a]
            w = high[b]
            high[x] = u if u > w else w
            x >>= 1
        out.append(">" if low[1] >= 0 else "<" if high[1] <= 0 else "?")
    print("\n".join(out))


main()

import re, sys
def main():
    data = sys.stdin.buffer.read().split()
    n, k = int(data[0]), int(data[1])
    full = (1 << k) - 1
    rows = [[1 << (c - 65) for c in r] for r in data[2:n + 2]]
    ans = 0
    # A run of equal columns that lack a letter adds the same for each of its columns: the letter was last seen before it.
    if k <= 8:
        packed = [int.from_bytes(bytes(r), "big") for r in rows]
        runs = re.compile(rb"(.)\1*", re.S).finditer
    for top in range(n):
        col = [0] * n
        x = 0
        for bottom in range(top, n):
            if k <= 8:
                x |= packed[bottom]
                b = x.to_bytes(n, "big")
                last = [-1] * k
                for m in runs(b):
                    s, e = m.span()
                    v = b[s]
                    if v == full:
                        ans += (s + e + 1) * (e - s) // 2
                        last = [e - 1] * k
                    else:
                        for j in range(k):
                            if v >> j & 1:
                                last[j] = e - 1
                        low = e
                        for j in range(k):
                            if not v >> j & 1 and last[j] < low:
                                low = last[j]
                        ans += (low + 1) * (e - s)
            else:
                col = [a | c for a, c in zip(col, rows[bottom])]
                last = [-1] * k
                for r, v in enumerate(col):
                    while v:
                        low = v & -v
                        last[low.bit_length() - 1] = r
                        v ^= low
                    ans += min(last) + 1
    print(ans)
main()

import sys

def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n, k = data[0], data[1]
    x = data[2:]
    rank = {v: i for i, v in enumerate(sorted(set(x)), 1)}
    r = [rank[v] for v in x]
    m = len(rank)
    f = [0] * (m + 1)
    inv = 0
    out = []
    for i in range(n):
        if i >= k:
            old = r[i - k]
            j = old
            while j <= m:
                f[j] -= 1
                j += j & -j
            j = old - 1
            while j:
                inv -= f[j]
                j &= j - 1
        cur = r[i]
        j = cur
        s = 0
        while j:
            s += f[j]
            j &= j - 1
        inv += (i if i < k else k - 1) - s
        j = cur
        while j <= m:
            f[j] += 1
            j += j & -j
        if i >= k - 1:
            out.append(inv)
    print(" ".join(map(str, out)))

main()

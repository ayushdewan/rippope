import sys


def main():
    data = sys.stdin.buffer.read().split()
    n, q = int(data[0]), int(data[1])
    x = data[2:n + 2]
    lefts = list(map(int, data[n + 2::2]))
    by_r = [[] for _ in range(n + 1)]
    for i, b in enumerate(map(int, data[n + 3::2])):
        by_r[b].append(i)
    tree = [0] * (n + 1)
    last = {}
    out = [0] * q
    total = 0
    for r in range(1, n + 1):
        v = x[r - 1]
        i = last.get(v, 0)
        if i:
            while i <= n:
                tree[i] -= 1
                i += i & -i
        else:
            total += 1
        last[v] = r
        i = r
        while i <= n:
            tree[i] += 1
            i += i & -i
        for k in by_r[r]:
            i = lefts[k] - 1
            s = total
            while i:
                s -= tree[i]
                i &= i - 1
            out[k] = s
    print("\n".join(map(str, out)))


main()

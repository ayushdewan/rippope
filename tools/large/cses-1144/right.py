import sys
from bisect import bisect_left, bisect_right

def main():
    data = sys.stdin.buffer.read().split()
    n, q = int(data[0]), int(data[1])
    p = list(map(int, data[2:n + 2]))
    queries = []
    values = set(p)
    for at in range(n + 2, n + 2 + 3 * q, 3):
        kind, a, b = data[at] == b"!", int(data[at + 1]), int(data[at + 2])
        queries.append((kind, a, b))
        if kind:
            values.add(b)
    values = sorted(values)
    size = len(values)
    index = {v: i + 1 for i, v in enumerate(values)}
    tree = [0] * (size + 1)
    for v in p:
        tree[index[v]] += 1
    for i in range(1, size + 1):
        j = i + (i & -i)
        if j <= size:
            tree[j] += tree[i]
    out = []
    for kind, a, b in queries:
        if kind:
            i = index[p[a - 1]]
            while i <= size:
                tree[i] -= 1
                i += i & -i
            p[a - 1] = b
            i = index[b]
            while i <= size:
                tree[i] += 1
                i += i & -i
        else:
            r = bisect_right(values, b)
            l = bisect_left(values, a)
            total = 0
            while r:
                total += tree[r]
                r &= r - 1
            while l:
                total -= tree[l]
                l &= l - 1
            out.append(total)
    print("\n".join(map(str, out)))

main()

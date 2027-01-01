import sys

def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n, m = data[0], data[1]
    size = 1
    while size < n:
        size *= 2
    tree = [0] * (2 * size)
    tree[size:size + n] = data[2:n + 2]
    for i in range(size - 1, 0, -1):
        tree[i] = max(tree[2 * i], tree[2 * i + 1])
    out = []
    for r in data[n + 2:]:
        if tree[1] < r:
            out.append(0)
            continue
        u = 1
        while u < size:
            u += u
            if tree[u] < r:
                u += 1
        out.append(u - size + 1)
        tree[u] -= r
        u >>= 1
        while u:
            a = tree[2 * u]
            b = tree[2 * u + 1]
            if b > a:
                a = b
            if tree[u] == a:
                break
            tree[u] = a
            u >>= 1
    print(" ".join(map(str, out)))

main()

import sys


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n, m, k = data[:3]
    pairs = iter(data[3:])
    keys = [a * (n + 1) + b if a < b else b * (n + 1) + a for a, b in zip(pairs, pairs)]
    broken = keys[m:]
    gone = set(broken)
    parent = list(range(n + 1))
    count = n

    def join(key):
        nonlocal count
        a, b = divmod(key, n + 1)
        while parent[a] != a:
            parent[a] = a = parent[parent[a]]
        while parent[b] != b:
            parent[b] = b = parent[parent[b]]
        if a != b:
            parent[a] = b
            count -= 1

    for key in keys[:m]:
        if key not in gone:
            join(key)
    out = [0] * k
    for i in range(k - 1, -1, -1):
        out[i] = count
        join(broken[i])
    print(" ".join(map(str, out)))


main()

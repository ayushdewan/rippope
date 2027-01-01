import sys


def main():
    s = sys.stdin.buffer.read().strip()
    n = len(s)
    # Suffix array by doubling the sorted length; then Kasai's common prefixes of neighbours.
    rank = list(s)
    order = sorted(range(n), key=rank.__getitem__)
    half = 1
    while True:
        base = n + 256
        key = [a * base + b for a, b in zip(rank, [r + 1 for r in rank[half:]] + [0] * min(half, n))]
        order.sort(key=key.__getitem__)
        rank = [0] * n
        last, kinds = -1, -1
        for i in order:
            if key[i] != last:
                last = key[i]
                kinds += 1
            rank[i] = kinds
        if kinds == n - 1:
            break
        half *= 2
    best, where, k = 0, 0, 0
    for i in range(n):
        r = rank[i]
        if r == n - 1:
            k = 0
            continue
        j = order[r + 1]
        end = n - max(i, j)
        while k < end and s[i + k] == s[j + k]:
            k += 1
        if k > best:
            best, where = k, i
        if k:
            k -= 1
    print(s[where:where + best].decode() if best else -1)


main()

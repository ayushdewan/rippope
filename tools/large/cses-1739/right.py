import sys


def main():
    data = sys.stdin.buffer.read().split()
    n, q = int(data[0]), int(data[1])
    grid = [[1 if c == 42 else 0 for c in row] for row in data[2:n + 2]]
    tree = [[0] * (n + 1)] + [[0] + row for row in grid]
    for row in tree[1:]:
        for j in range(1, n + 1):
            k = j + (j & -j)
            if k <= n:
                row[k] += row[j]
    for i in range(1, n + 1):
        k = i + (i & -i)
        if k <= n:
            tree[k] = [a + b for a, b in zip(tree[k], tree[i])]
    out = []
    at = n + 2
    for _ in range(q):
        if data[at] == b"1":
            y, x = int(data[at + 1]), int(data[at + 2])
            at += 3
            row = grid[y - 1]
            d = -1 if row[x - 1] else 1
            row[x - 1] ^= 1
            while y <= n:
                line = tree[y]
                j = x
                while j <= n:
                    line[j] += d
                    j += j & -j
                y += y & -y
        else:
            top, left = int(data[at + 1]) - 1, int(data[at + 2]) - 1
            bottom, right = int(data[at + 3]), int(data[at + 4])
            at += 5
            total = 0
            for y, sign in ((bottom, 1), (top, -1)):
                while y:
                    line = tree[y]
                    j = right
                    while j:
                        total += sign * line[j]
                        j &= j - 1
                    j = left
                    while j:
                        total -= sign * line[j]
                        j &= j - 1
                    y &= y - 1
            out.append(total)
    print("\n".join(map(str, out)))


main()

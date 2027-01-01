import sys


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n = data[0]
    parent = list(range(n + 1))
    total = used = 0
    for c, a, b in sorted(zip(data[4::3], data[2::3], data[3::3])):
        while parent[a] != a:
            parent[a] = a = parent[parent[a]]
        while parent[b] != b:
            parent[b] = b = parent[parent[b]]
        if a != b:
            parent[a] = b
            total += c
            used += 1
    print(total if used == n - 1 else "IMPOSSIBLE")


main()

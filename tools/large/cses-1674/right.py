import sys


def main():
    data = sys.stdin.buffer.read().split()
    n = int(data[0])
    boss = [0, 0] + list(map(int, data[1:]))
    under = [[] for _ in range(n + 1)]
    for i in range(2, n + 1):
        under[boss[i]].append(i)
    order = [1]
    for u in order:
        order += under[u]
    sub = [0] * (n + 1)
    for u in order[:0:-1]:
        sub[boss[u]] += sub[u] + 1
    print(" ".join(map(str, sub[1:])))


main()

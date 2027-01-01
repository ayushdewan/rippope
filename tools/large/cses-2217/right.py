import sys


def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n, m = data[0], data[1]
    x = [0] + data[2:n + 2]
    pos = [0] * (n + 2)
    for i in range(1, n + 1):
        pos[x[i]] = i
    pos[n + 1] = n + 1
    rounds = 1 + sum([pos[v] < pos[v - 1] for v in range(2, n + 1)])
    out = []
    it = iter(data[n + 2:])
    for a, b in zip(it, it):
        u, v = x[a], x[b]
        touched = {u, u + 1, v, v + 1}
        for w in touched:
            if pos[w] < pos[w - 1]:
                rounds -= 1
        x[a], x[b] = v, u
        pos[u], pos[v] = b, a
        for w in touched:
            if pos[w] < pos[w - 1]:
                rounds += 1
        out.append(rounds)
    print("\n".join(map(str, out)))


main()

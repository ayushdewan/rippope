import sys

def main():
    data = sys.stdin.buffer.read().split()
    n, m = int(data[0]), int(data[1])
    s = [c - 97 for c in data[2]]
    g = [[] for _ in range(n)]
    into = [0] * n
    for i in range(3, 3 + 2 * m, 2):
        y = int(data[i + 1]) - 1
        g[int(data[i]) - 1].append(y)
        into[y] += 1
    dp = [None] * n
    order = [i for i in range(n) if into[i] == 0]
    best = 0
    for u in order:
        d = dp[u] or [0] * 26
        dp[u] = None
        d[s[u]] += 1
        if d[s[u]] > best:
            best = d[s[u]]
        for v in g[u]:
            if dp[v] is None:
                dp[v] = d[:]
            else:
                dp[v] = list(map(max, dp[v], d))
            into[v] -= 1
            if into[v] == 0:
                order.append(v)
    print(best if len(order) == n else -1)

main()

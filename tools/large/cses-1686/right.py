import sys

def main():
    data = sys.stdin.buffer.read().split()
    n, m = int(data[0]), int(data[1])
    coins = list(map(int, data[2:n + 2]))
    adj = [[] for _ in range(n)]
    for a, b in zip(data[n + 2::2], data[n + 3::2]):
        adj[int(a) - 1].append(int(b) - 1)
    # Tarjan without recursion; groups are closed after everything they lead to
    num = [0] * n
    low = [0] * n
    done = [False] * n
    best = [0] * n
    open_ = []
    timer = 0
    answer = 0
    for s in range(n):
        if num[s]:
            continue
        timer += 1
        num[s] = low[s] = timer
        open_.append(s)
        stack = [(s, iter(adj[s]))]
        while stack:
            u, it = stack[-1]
            for v in it:
                if not num[v]:
                    timer += 1
                    num[v] = low[v] = timer
                    open_.append(v)
                    stack.append((v, iter(adj[v])))
                    break
                if not done[v] and num[v] < low[u]:
                    low[u] = num[v]
            else:
                stack.pop()
                if stack:
                    p = stack[-1][0]
                    if low[u] < low[p]:
                        low[p] = low[u]
                if low[u] == num[u]:
                    group = []
                    while True:
                        v = open_.pop()
                        group.append(v)
                        if v == u:
                            break
                    total = after = 0
                    for v in group:
                        total += coins[v]
                        for w in adj[v]:
                            if done[w] and best[w] > after:
                                after = best[w]
                    total += after
                    for v in group:
                        best[v] = total
                        done[v] = True
                    if total > answer:
                        answer = total
    print(answer)

main()

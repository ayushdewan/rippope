import sys

def main():
    data = list(map(int, sys.stdin.buffer.read().split()))
    n = data[0]
    adj = [[] for _ in range(n + 1)]
    for a, b in zip(data[2::2], data[3::2]):
        adj[a].append(b)
    par = [0] * (n + 1)
    par[1] = -1
    q = [1]
    for u in q:
        for v in adj[u]:
            if not par[v]:
                par[v] = u
                q.append(v)
    route = [n]
    while route[-1] != 1:
        route.append(par[route[-1]])
    route.reverse()
    at = [-1] * (n + 1)
    for i, u in enumerate(route):
        at[u] = i
    # how far along the route one can get without using it in between
    seen = [False] * (n + 1)
    far = 0
    ans = []
    for i, u in enumerate(route):
        if far <= i:
            ans.append(u)
        seen[u] = True
        stack = [u]
        while stack:
            x = stack.pop()
            for v in adj[x]:
                j = at[v]
                if j >= 0:
                    if j > far:
                        far = j
                elif not seen[v]:
                    seen[v] = True
                    stack.append(v)
    ans.sort()
    print(len(ans))
    print(" ".join(map(str, ans)))

main()

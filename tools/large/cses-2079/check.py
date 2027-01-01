import sys
from collections import deque


def strict_int(s):
    if not s or not s.isdigit():
        return None
    if len(s) > 1 and s[0] == "0":
        return None
    return int(s)


def main():
    if len(sys.argv) != 4:
        sys.exit(1)
    in_path, _, act_path = sys.argv[1:4]
    with open(in_path) as f:
        it = f.read().split()
    n = int(it[0])
    adj = [[] for _ in range(n + 1)]
    idx = 1
    for _ in range(n - 1):
        a = int(it[idx])
        b = int(it[idx + 1])
        idx += 2
        adj[a].append(b)
        adj[b].append(a)

    with open(act_path) as f:
        act = f.read().split()
    if len(act) != 1:
        sys.exit(1)
    c = strict_int(act[0])
    if c is None or not (1 <= c <= n):
        sys.exit(1)

    limit = n // 2
    vis = bytearray(n + 1)
    vis[c] = 1
    for nb in adj[c]:
        if vis[nb]:
            continue
        cnt = 0
        q = deque([nb])
        vis[nb] = 1
        while q:
            u = q.popleft()
            cnt += 1
            for v in adj[u]:
                if not vis[v]:
                    vis[v] = 1
                    q.append(v)
        if cnt > limit:
            sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.exit(1)

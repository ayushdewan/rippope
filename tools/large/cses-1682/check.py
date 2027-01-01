from collections import deque
import sys

if len(sys.argv) != 4:
    sys.exit(1)

inp_path, exp_path, act_path = sys.argv[1], sys.argv[2], sys.argv[3]

try:
    inp = open(inp_path).read().split()
    n = int(inp[0])
    m = int(inp[1])
    adj = [[] for _ in range(n + 1)]
    idx = 2
    for _ in range(m):
        u = int(inp[idx])
        v = int(inp[idx + 1])
        idx += 2
        adj[u].append(v)

    exp_toks = open(exp_path).read().split()
    act_toks = open(act_path).read().split()
except Exception:
    sys.exit(1)

if not exp_toks or not act_toks:
    sys.exit(1)

if exp_toks[0] == "YES":
    if len(act_toks) != 1 or act_toks[0] != "YES":
        sys.exit(1)
    sys.exit(0)

if exp_toks[0] == "NO":
    if len(act_toks) != 3 or act_toks[0] != "NO":
        sys.exit(1)
    try:
        a = int(act_toks[1])
        b = int(act_toks[2])
    except ValueError:
        sys.exit(1)
    if not (1 <= a <= n and 1 <= b <= n) or a == b:
        sys.exit(1)
    vis = bytearray(n + 1)
    vis[a] = 1
    q = deque([a])
    while q:
        u = q.popleft()
        if u == b:
            sys.exit(1)
        for v in adj[u]:
            if not vis[v]:
                vis[v] = 1
                q.append(v)
    sys.exit(0)

sys.exit(1)

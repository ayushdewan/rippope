#!/usr/bin/env python3
import sys

def fail():
    sys.exit(1)

if len(sys.argv) != 4:
    fail()

inp_path, exp_path, act_path = sys.argv[1], sys.argv[2], sys.argv[3]

try:
    in_toks = open(inp_path).read().split()
    n = int(in_toks[0])
    m = int(in_toks[1])
    adj = [[] for _ in range(n + 1)]
    radj = [[] for _ in range(n + 1)]
    idx = 2
    for _ in range(m):
        a = int(in_toks[idx]); b = int(in_toks[idx + 1])
        idx += 2
        adj[a].append(b)
        radj[b].append(a)

    # Parse actual output strictly
    act_lines = open(act_path).read().splitlines()
    while act_lines and act_lines[-1].strip() == "":
        act_lines.pop()
    if len(act_lines) != 2:
        fail()
    k_toks = act_lines[0].split()
    if len(k_toks) != 1:
        fail()
    k = int(k_toks[0])
    lbl_toks = act_lines[1].split()
    if len(lbl_toks) != n:
        fail()
    act = [0] + [int(x) for x in lbl_toks]

    if not (1 <= k <= n):
        fail()
    used = [False] * (k + 1)
    for u in range(1, n + 1):
        if not (1 <= act[u] <= k):
            fail()
        used[act[u]] = True
    if not all(used[1:]):
        fail()

    # Compute true SCCs from INPUT using iterative Kosaraju
    vis = [False] * (n + 1)
    order = []
    for s in range(1, n + 1):
        if vis[s]:
            continue
        stack = [(s, 0)]
        vis[s] = True
        while stack:
            u, i = stack[-1]
            if i < len(adj[u]):
                stack[-1] = (u, i + 1)
                v = adj[u][i]
                if not vis[v]:
                    vis[v] = True
                    stack.append((v, 0))
            else:
                order.append(u)
                stack.pop()

    scc = [0] * (n + 1)
    true_k = 0
    for s in reversed(order):
        if scc[s]:
            continue
        true_k += 1
        st = [s]
        scc[s] = true_k
        while st:
            u = st.pop()
            for v in radj[u]:
                if not scc[v]:
                    scc[v] = true_k
                    st.append(v)

    if k != true_k:
        fail()

    # Verify exact bijection between scc[u] and act[u]
    s_to_a = {}
    a_to_s = {}
    for u in range(1, n + 1):
        su, au = scc[u], act[u]
        if su in s_to_a and s_to_a[su] != au:
            fail()
        if au in a_to_s and a_to_s[au] != su:
            fail()
        s_to_a[su] = au
        a_to_s[au] = su
except Exception:
    fail()

sys.exit(0)

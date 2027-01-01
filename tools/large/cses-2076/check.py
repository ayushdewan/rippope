import sys


def compute_bridges(n, edges):
    adj = [[] for _ in range(n + 1)]
    for a, b in edges:
        adj[a].append(b)
        adj[b].append(a)

    tin = [0] * (n + 1)
    low = [0] * (n + 1)
    timer = 0
    bridges = set()

    tin[1] = low[1] = 1
    timer = 1
    stack = [[1, 0, 0]]
    while stack:
        frame = stack[-1]
        u, p, idx = frame
        if idx < len(adj[u]):
            v = adj[u][idx]
            frame[2] = idx + 1
            if v == p:
                continue
            if tin[v] != 0:
                if tin[v] < low[u]:
                    low[u] = tin[v]
            else:
                timer += 1
                tin[v] = low[v] = timer
                stack.append([v, u, 0])
        else:
            stack.pop()
            if p != 0:
                if low[u] < low[p]:
                    low[p] = low[u]
                if low[u] > tin[p]:
                    bridges.add((p, u) if p < u else (u, p))
    return bridges


def parse_nonneg_int(tok):
    if not tok or not tok.isdigit():
        return None
    return int(tok)


def main():
    if len(sys.argv) != 4:
        sys.exit(1)
    inp_path, exp_path, act_path = sys.argv[1], sys.argv[2], sys.argv[3]

    try:
        inp_lines = open(inp_path).read().splitlines()
        n, m = map(int, inp_lines[0].split())
        edges = []
        for i in range(1, m + 1):
            a, b = map(int, inp_lines[i].split())
            edges.append((a, b))
    except Exception:
        sys.exit(1)

    true_bridges = compute_bridges(n, edges)

    try:
        exp_lines = [ln.strip() for ln in open(exp_path).read().splitlines() if ln.strip()]
        exp_k = parse_nonneg_int(exp_lines[0].split()[0])
    except Exception:
        sys.exit(1)

    try:
        act_text = open(act_path).read()
    except Exception:
        sys.exit(1)

    act_lines = [ln.strip() for ln in act_text.splitlines()]
    while act_lines and act_lines[-1] == "":
        act_lines.pop()
    if not act_lines:
        sys.exit(1)

    first = act_lines[0].split()
    if len(first) != 1:
        sys.exit(1)
    k = parse_nonneg_int(first[0])
    if k is None or exp_k is None or k != exp_k:
        sys.exit(1)
    if len(act_lines) != k + 1:
        sys.exit(1)

    got = set()
    for i in range(1, k + 1):
        parts = act_lines[i].split()
        if len(parts) != 2:
            sys.exit(1)
        a = parse_nonneg_int(parts[0])
        b = parse_nonneg_int(parts[1])
        if a is None or b is None:
            sys.exit(1)
        if not (1 <= a <= n and 1 <= b <= n) or a == b:
            sys.exit(1)
        e = (a, b) if a < b else (b, a)
        if e in got:
            sys.exit(1)
        got.add(e)

    if got != true_bridges:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    main()

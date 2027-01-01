import sys


def strict_int(s):
    if not s:
        return None
    if s[0] in "+-" or not s.isdigit():
        return None
    if len(s) > 1 and s[0] == "0":
        return None
    return int(s)


def main():
    if len(sys.argv) != 4:
        sys.exit(1)
    in_path, exp_path, act_path = sys.argv[1:4]
    with open(in_path) as f:
        it = f.read().split()
    n = int(it[0])
    m = int(it[1])
    edges = set()
    idx = 2
    for _ in range(m):
        a = int(it[idx])
        b = int(it[idx + 1])
        idx += 2
        edges.add((a, b) if a < b else (b, a))

    with open(exp_path) as f:
        exp_tokens = f.read().split()
    with open(act_path) as f:
        act_tokens = f.read().split()

    if not act_tokens:
        sys.exit(1)

    if exp_tokens == ["IMPOSSIBLE"]:
        sys.exit(0 if act_tokens == ["IMPOSSIBLE"] else 1)

    k_exp = int(exp_tokens[0])
    k_act = strict_int(act_tokens[0])
    if k_act is None or k_act != k_exp:
        sys.exit(1)
    if len(act_tokens) != k_exp + 1:
        sys.exit(1)

    path = []
    for tok in act_tokens[1:]:
        v = strict_int(tok)
        if v is None or not (1 <= v <= n):
            sys.exit(1)
        path.append(v)

    if path[0] != 1 or path[-1] != n:
        sys.exit(1)
    if len(set(path)) != k_exp:
        sys.exit(1)
    for i in range(k_exp - 1):
        u, v = path[i], path[i + 1]
        edge = (u, v) if u < v else (v, u)
        if edge not in edges:
            sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.exit(1)

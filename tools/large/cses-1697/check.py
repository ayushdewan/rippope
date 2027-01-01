import sys


def strict_int(s):
    if not s or not s.isdigit():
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
    want = [int(it[i + 1]) for i in range(n)]

    with open(exp_path) as f:
        exp_toks = f.read().split()
    with open(act_path) as f:
        act_toks = f.read().split()

    if not act_toks:
        sys.exit(1)
    if exp_toks == ["IMPOSSIBLE"]:
        sys.exit(0 if act_toks == ["IMPOSSIBLE"] else 1)

    k = strict_int(act_toks[0])
    if k is None or 2 * k != sum(want):
        sys.exit(1)
    if len(act_toks) != 1 + 2 * k:
        sys.exit(1)

    deg = [0] * n
    seen = set()
    idx = 1
    for _ in range(k):
        a = strict_int(act_toks[idx])
        b = strict_int(act_toks[idx + 1])
        idx += 2
        if a is None or b is None:
            sys.exit(1)
        if not (1 <= a <= n and 1 <= b <= n) or a == b:
            sys.exit(1)
        e = (a, b) if a < b else (b, a)
        if e in seen:
            sys.exit(1)
        seen.add(e)
        deg[a - 1] += 1
        deg[b - 1] += 1

    if deg != want:
        sys.exit(1)
    sys.exit(0)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.exit(1)

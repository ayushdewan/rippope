import sys

def fail():
    sys.exit(1)

def main():
    try:
        in_tok = open(sys.argv[1]).read().split()
        exp_tok = open(sys.argv[2]).read().split()
        act_tok = open(sys.argv[3]).read().split()
    except Exception:
        fail()
    if not exp_tok or not act_tok:
        fail()
    if exp_tok == ["IMPOSSIBLE"]:
        if act_tok == ["IMPOSSIBLE"]:
            sys.exit(0)
        fail()
    n = int(in_tok[0])
    m = int(in_tok[1])
    if len(act_tok) != m + 1:
        fail()
    try:
        path = [int(x) for x in act_tok]
    except ValueError:
        fail()
    if path[0] != 1 or path[-1] != 1:
        fail()
    for v in path:
        if not (1 <= v <= n):
            fail()
    edges = set()
    idx = 2
    for _ in range(m):
        a = int(in_tok[idx]); b = int(in_tok[idx + 1])
        idx += 2
        if a > b:
            a, b = b, a
        edges.add((a, b))
    used = set()
    for i in range(m):
        a, b = path[i], path[i + 1]
        if a > b:
            a, b = b, a
        if (a, b) not in edges or (a, b) in used:
            fail()
        used.add((a, b))
    if len(used) != m:
        fail()
    sys.exit(0)

if __name__ == "__main__":
    main()

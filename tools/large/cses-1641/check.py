import sys

if len(sys.argv) != 4:
    sys.exit(1)

inp_path, exp_path, act_path = sys.argv[1], sys.argv[2], sys.argv[3]
try:
    inp_tokens = open(inp_path).read().split()
    n = int(inp_tokens[0])
    x = int(inp_tokens[1])
    a = [int(v) for v in inp_tokens[2:2 + n]]
    exp_tokens = open(exp_path).read().split()
    act_tokens = open(act_path).read().split()
except Exception:
    sys.exit(1)

if not exp_tokens or not act_tokens:
    sys.exit(1)

if exp_tokens == ["IMPOSSIBLE"]:
    sys.exit(0 if act_tokens == ["IMPOSSIBLE"] else 1)

if len(act_tokens) != 3:
    sys.exit(1)

pos = []
for tok in act_tokens:
    if not tok.isdigit():
        sys.exit(1)
    v = int(tok)
    if not (1 <= v <= n):
        sys.exit(1)
    pos.append(v)

if len(set(pos)) != 3:
    sys.exit(1)

if a[pos[0] - 1] + a[pos[1] - 1] + a[pos[2] - 1] == x:
    sys.exit(0)
sys.exit(1)

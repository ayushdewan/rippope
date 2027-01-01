import sys

if len(sys.argv) != 4:
    sys.exit(1)

try:
    inp = open(sys.argv[1]).read().split()
    exp = open(sys.argv[2]).read().split()
    act = open(sys.argv[3]).read().split()
except OSError:
    sys.exit(1)

if len(inp) < 2 or not exp:
    sys.exit(1)

n = int(inp[0])
m = int(inp[1])
edges = set()
idx = 2
for _ in range(m):
    a = int(inp[idx])
    b = int(inp[idx + 1])
    edges.add((a, b))
    idx += 2

if exp == ["IMPOSSIBLE"]:
    sys.exit(0 if act == ["IMPOSSIBLE"] else 1)

if len(act) < 4:
    sys.exit(1)

for tok in act:
    if not tok.isdigit():
        sys.exit(1)

k = int(act[0])
if str(k) != act[0] or k < 3 or len(act) != k + 1:
    sys.exit(1)

route = []
for tok in act[1:]:
    v = int(tok)
    if str(v) != tok or not (1 <= v <= n):
        sys.exit(1)
    route.append(v)

if route[0] != route[-1]:
    sys.exit(1)
if len(set(route[:-1])) != k - 1:
    sys.exit(1)
for i in range(k - 1):
    if (route[i], route[i + 1]) not in edges:
        sys.exit(1)

sys.exit(0)

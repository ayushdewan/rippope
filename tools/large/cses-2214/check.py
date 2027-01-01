#!/usr/bin/env python3
import sys

if len(sys.argv) != 4:
    sys.exit(1)

inp_path, _, act_path = sys.argv[1], sys.argv[2], sys.argv[3]

try:
    inp = open(inp_path).read().split()
    n, k = int(inp[0]), int(inp[1])
    toks = open(act_path).read().split()
except Exception:
    sys.exit(1)

if len(toks) != n:
    sys.exit(1)

arr = []
seen = set()
for tok in toks:
    try:
        v = int(tok)
    except ValueError:
        sys.exit(1)
    if str(v) != tok or not (1 <= v <= n) or v in seen:
        sys.exit(1)
    seen.add(v)
    arr.append(v)

# Count inversions using a Fenwick tree
bit = [0] * (n + 1)
def add(i):
    while i <= n:
        bit[i] += 1
        i += i & -i

def query(i):
    s = 0
    while i > 0:
        s += bit[i]
        i -= i & -i
    return s

inv = 0
for idx, v in enumerate(arr):
    inv += idx - query(v)
    add(v)

sys.exit(0 if inv == k else 1)

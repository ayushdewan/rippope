#!/usr/bin/env python3
import sys

if len(sys.argv) != 4:
    sys.exit(1)

inp_path, exp_path, act_path = sys.argv[1], sys.argv[2], sys.argv[3]

try:
    n = int(open(inp_path).read().strip())
    exp = open(exp_path).read().strip()
    act_raw = open(act_path).read()
except Exception:
    sys.exit(1)

act_tokens = act_raw.split()
if exp == "NO SOLUTION":
    sys.exit(0 if act_tokens == ["NO", "SOLUTION"] else 1)

if len(act_tokens) != n:
    sys.exit(1)

arr = []
seen = set()
for tok in act_tokens:
    try:
        v = int(tok)
    except ValueError:
        sys.exit(1)
    if str(v) != tok:
        sys.exit(1)
    if not (1 <= v <= n) or v in seen:
        sys.exit(1)
    seen.add(v)
    arr.append(v)

for i in range(n - 1):
    if abs(arr[i] - arr[i + 1]) == 1:
        sys.exit(1)

sys.exit(0)

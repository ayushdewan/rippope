#!/usr/bin/env python3
import sys

def main():
    if len(sys.argv) != 4:
        sys.exit(1)
    try:
        with open(sys.argv[1]) as f:
            in_toks = f.read().split()
        with open(sys.argv[2]) as f:
            exp_toks = f.read().split()
        with open(sys.argv[3]) as f:
            act_toks = f.read().split()
    except OSError:
        sys.exit(1)

    if len(in_toks) != 1 or not exp_toks or not act_toks:
        sys.exit(1)

    n = int(in_toks[0])
    expected = exp_toks[0]
    verdict = act_toks[0]

    if verdict not in ("YES", "NO"):
        sys.exit(1)
    if verdict != expected:
        sys.exit(1)
    if verdict == "NO":
        sys.exit(0 if len(act_toks) == 1 else 1)

    idx = 1
    def read_int():
        nonlocal idx
        if idx >= len(act_toks):
            sys.exit(1)
        tok = act_toks[idx]
        idx += 1
        try:
            val = int(tok)
        except ValueError:
            sys.exit(1)
        if str(val) != tok:
            sys.exit(1)
        return val

    k1 = read_int()
    if not (0 <= k1 <= n):
        sys.exit(1)
    s1 = [read_int() for _ in range(k1)]

    k2 = read_int()
    if not (0 <= k2 <= n):
        sys.exit(1)
    s2 = [read_int() for _ in range(k2)]

    if idx != len(act_toks):
        sys.exit(1)
    if k1 + k2 != n:
        sys.exit(1)

    seen = set()
    sum1 = 0
    for x in s1:
        if not (1 <= x <= n) or x in seen:
            sys.exit(1)
        seen.add(x)
        sum1 += x

    sum2 = 0
    for x in s2:
        if not (1 <= x <= n) or x in seen:
            sys.exit(1)
        seen.add(x)
        sum2 += x

    if len(seen) != n or sum1 != sum2:
        sys.exit(1)
    sys.exit(0)

if __name__ == "__main__":
    main()

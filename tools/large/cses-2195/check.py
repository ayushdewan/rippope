#!/usr/bin/env python3
import sys


def read_ints(path):
    with open(path, "rb") as f:
        raw = f.read()
    toks = raw.split()
    out = []
    for t in toks:
        s = t.decode("ascii", "replace")
        if not (s.lstrip("-").isdigit() and s.isascii()):
            return None
        if s.startswith("-") and (len(s) == 1 or s[1] == "0" or s == "-0"):
            return None
        if len(s) > 1 and s[0] == "0":
            return None
        if len(s) > 20:
            return None
        out.append(int(s))
    return out


def main():
    inp = read_ints(sys.argv[1])
    exp = read_ints(sys.argv[2])
    act = read_ints(sys.argv[3])
    if act is None or len(act) < 1:
        return 1
    k = act[0]
    if k < 0 or len(act) != 1 + 2 * k:
        return 1
    n = inp[0]
    given = set((inp[1 + 2 * i], inp[2 + 2 * i]) for i in range(n))
    want_k = exp[0]
    want = set((exp[1 + 2 * i], exp[2 + 2 * i]) for i in range(want_k))
    got = [(act[1 + 2 * i], act[2 + 2 * i]) for i in range(k)]
    if len(set(got)) != k:
        return 1
    if not set(got) <= given:
        return 1
    if set(got) != want:
        return 1
    return 0


try:
    sys.exit(main())
except Exception:
    sys.exit(1)

#!/usr/bin/env python3
import re
import sys

INT_RE = re.compile(r"^\d+$")


def fail():
    sys.exit(1)


def main():
    if len(sys.argv) != 4:
        fail()
    in_path, _exp_path, act_path = sys.argv[1], sys.argv[2], sys.argv[3]

    try:
        in_tokens = open(in_path, encoding="utf-8").read().split()
        n = int(in_tokens[0])
        arr = [int(x) for x in in_tokens[1 : n + 1]]
    except Exception:
        fail()

    try:
        act_text = open(act_path, encoding="utf-8").read()
    except Exception:
        fail()

    tokens = act_text.split()
    if not tokens:
        fail()
    if not INT_RE.match(tokens[0]):
        fail()
    k = int(tokens[0])
    if not (0 <= k <= n):
        fail()
    if len(tokens) != 1 + 2 * k:
        fail()

    for idx in range(k):
        sa = tokens[1 + 2 * idx]
        sb = tokens[2 + 2 * idx]
        if not (INT_RE.match(sa) and INT_RE.match(sb)):
            fail()
        a = int(sa)
        b = int(sb)
        if not (1 <= a <= b <= n):
            fail()
        arr[a - 1 : b] = arr[a - 1 : b][::-1]

    if arr != list(range(1, n + 1)):
        fail()
    sys.exit(0)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
from fractions import Fraction
import sys

TOL = Fraction(1, 1000000)


def parse_int(tok):
    v = int(tok)
    if str(v) != tok:
        raise ValueError
    return v


def main():
    try:
        in_toks = open(sys.argv[1]).read().split()
        n = int(in_toks[0])
        a = [int(t) for t in in_toks[1 : 1 + n]]
        b = [int(t) for t in in_toks[1 + n : 1 + 2 * n]]

        exp_toks = open(sys.argv[2]).read().split()
        if len(exp_toks) != 2:
            sys.exit(1)
        p_exp = parse_int(exp_toks[0])
        q_exp = parse_int(exp_toks[1])
        if not (1 <= p_exp <= n and 1 <= q_exp <= n):
            sys.exit(1)

        act_toks = open(sys.argv[3]).read().split()
        if len(act_toks) != 2:
            sys.exit(1)
        p_act = parse_int(act_toks[0])
        q_act = parse_int(act_toks[1])
        if not (1 <= p_act <= n and 1 <= q_act <= n):
            sys.exit(1)

        opt = Fraction(sum(a[:p_exp]) + sum(b[:q_exp]), p_exp + q_exp)
        got = Fraction(sum(a[:p_act]) + sum(b[:q_act]), p_act + q_act)
        diff = abs(opt - got)
        if diff <= TOL * max(Fraction(1), abs(opt)):
            sys.exit(0)
        sys.exit(1)
    except SystemExit:
        raise
    except Exception:
        sys.exit(1)


if __name__ == "__main__":
    main()

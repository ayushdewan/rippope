import sys


def parse_int(tok):
    v = int(tok)
    if str(v) != tok:
        raise ValueError("bad int")
    return v


def main():
    try:
        exp_toks = open(sys.argv[2]).read().split()
        if not exp_toks:
            sys.exit(1)
        k_exp = parse_int(exp_toks[0])
        if len(exp_toks) != k_exp + 1:
            sys.exit(1)
        want_set = {parse_int(t) for t in exp_toks[1:]}

        act_toks = open(sys.argv[3]).read().split()
        if not act_toks:
            sys.exit(1)
        k_act = parse_int(act_toks[0])
        if k_act != k_exp or len(act_toks) != k_act + 1:
            sys.exit(1)
        got_set = set()
        for t in act_toks[1:]:
            v = parse_int(t)
            if v in got_set:
                sys.exit(1)
            got_set.add(v)
        if got_set != want_set:
            sys.exit(1)
        sys.exit(0)
    except SystemExit:
        raise
    except Exception:
        sys.exit(1)


if __name__ == "__main__":
    main()

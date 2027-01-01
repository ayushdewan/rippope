import sys


def main():
    try:
        s = open(sys.argv[1]).read().strip()
        exp = open(sys.argv[2]).read().strip()
        raw = open(sys.argv[3]).read().splitlines()
        while raw and raw[-1] == "":
            raw.pop()
        if len(raw) != 1:
            sys.exit(1)
        act = raw[0].strip()
        if not act or any(c.isspace() for c in act):
            sys.exit(1)
        if exp == "-1":
            sys.exit(0 if act == "-1" else 1)
        if act == "-1" or len(act) != len(exp):
            sys.exit(1)
        if any(not ('a' <= c <= 'z') for c in act):
            sys.exit(1)
        p1 = s.find(act)
        if p1 == -1:
            sys.exit(1)
        p2 = s.find(act, p1 + 1)
        sys.exit(0 if p2 != -1 else 1)
    except SystemExit:
        raise
    except Exception:
        sys.exit(1)


if __name__ == "__main__":
    main()

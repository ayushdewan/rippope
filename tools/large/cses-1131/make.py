from shared import Dice

ID = "cses/1131"
SIZE = "72,000 nodes"
LIMIT_MS = 1000
SMALL = 6


def make(divisor=1):
    # A long spine with a leaf on every node and two long tails: deep, so no search from any node ends early, and with so many
    # leaves that starting only at leaves is no help either. Node numbers run along the branches, so the text packs.
    n, dice = 72000 // divisor, Dice(1131)
    spine, tail = n // 3, n // 6
    near, far = spine // 6, spine - spine // 7
    edges = [(i - 1, i) for i in range(1, spine)]
    edges += [(i, spine + i) for i in range(spine)]
    used = 2 * spine
    for foot in (near, far):
        for _ in range(tail):
            edges.append((foot, used))
            foot, used = used, used + 1
    edges += [(dice.number(0, spine - 1), v) for v in range(used, n)]
    label = lambda i: i + 1
    return "\n".join([str(n), *(f"{label(a)} {label(b)}" for a, b in edges)]) + "\n"

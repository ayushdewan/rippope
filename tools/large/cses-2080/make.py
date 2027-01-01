from shared import Dice

ID = "cses/2080"
LIMIT_MS = 1000
SIZE = "95,000 nodes on a long path with short branches"
SMALL = 20


def make(divisor=1):
    # Slow: k is half the length of a very long path. A walk from every node goes far both ways, and a table of depths
    # built for each node from its child's has tens of thousands of entries to copy at most of them.
    n, k, dice = 95000 // divisor, 46000 // divisor, Dice(2080)
    spine = 90000 // divisor
    edges = [f"{i} {i + 1}" for i in range(1, spine)]
    step = spine // (n - spine)
    for j in range(n - spine):
        edges.append(f"{j * step + dice.number(1, step)} {spine + j + 1}")
    return "\n".join([f"{n} {k}", *edges]) + "\n"

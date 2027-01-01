from shared import Dice, line, repeat

ID = "cses/1686"
SIZE = "50,000 rooms and 56,000 tunnels"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # Slow: reachability from each room, once per room or once per group of rooms that reach each other.
    # Two one-way chains of 25,000 rooms. The numbers run up the odd ones from the front and down the even ones from the back,
    # so that taking rooms by number, either way, eats a chain from its ends and leaves a long stretch to walk.
    n, dice = 50000 // divisor, Dice(1686)
    half = n // 2
    chains = []
    for first in (0, half):
        labels = list(range(first + 1, first + half + 1, 2)) + list(range(first + half, first + 1, -2))
        chains.append(labels)
    edges = []
    for c in chains:
        edges += [(c[i], c[i + 1]) for i in range(half - 1)]
        # a few small loops, and shortcuts that never pay
        edges += [(c[i + 1], c[i]) for i in range(7, half - 1, 40)]
    m = 56000 // divisor
    s = 0
    while len(edges) < m:
        c = chains[s % 2]
        i = (s // 2 * 4) % (half - 3)
        edges.append((c[i], c[i + 2]))
        s += 1
    coins = repeat([dice.number(90000, 99999) for _ in range(1000)], n)
    return "\n".join([f"{n} {len(edges)}", line(coins), *(f"{a} {b}" for a, b in edges)]) + "\n"

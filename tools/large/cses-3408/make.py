from shared import Dice, line

ID = "cses/3408"
SIZE = "40,000 nodes and 24,000 edge sets"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # Slow: every set asks about edges of the heaviest weight, so whoever builds the forest anew for a set has to join nearly
    # all 40,000 nodes first, also when only the edges of a lightest tree are kept. The light edges are long paths; a heavy
    # edge joins two of them, and every pair of paths that is joined is joined twice: both edges together are a cycle.
    n, paths, q, dice = 40000 // divisor, 200 // divisor, 24000 // divisor, Dice(3408)
    pairs, long = 4000 // divisor, 200
    light = [f"{v} {v + 1} {1 + v % 7}" for v in range(1, n) if v % long]
    ends = [(i, i + 1) for i in range(paths - 1)]
    seen = set(ends)
    while len(ends) < pairs:
        a, b = dice.different(2, 0, paths - 1)
        a, b = min(a, b), max(a, b)
        ends.append((a, b))
    heavy, used = [], set()
    for copy in range(2):
        for a, b in ends:
            while True:
                u, v = a * long + dice.number(1, long), b * long + dice.number(1, long)
                if (u, v) not in used:
                    break
            used.add((u, v))
            heavy.append(f"{u} {v} 1000000000")
    first = len(light) + 1
    kinds = [dice.number(0, 9) for _ in range(97)]
    sets = []
    for i in range(q):
        j, kind = i % pairs, kinds[i % 97]
        other = (j + 1 + i // pairs + kind) % pairs
        if kind < 4:  # the two edges between the same two paths: NO
            ids = [first + j, first + pairs + j]
        elif kind < 9:
            ids = [first + j, first + pairs + other]
        else:
            ids = [1 + (i * 3) % len(light), first + j, first + other]
        sets.append(f"{len(ids)}\n{line(ids)}")
    edges = light + heavy
    return "\n".join([f"{n} {len(edges)} {q}", *edges, *sets]) + "\n"

from shared import Dice

ID = "cses/1677"
SIZE = "62,000 computers and 13,000 breakdowns"
LIMIT_MS = 1000
SMALL = 8


def make(divisor=1):
    # Slow: a chain of 40,000 computers, and on it 11,000 tails of two computers. When a tail comes off, a search from the chain's
    # end of the broken connection (named first in three of four) walks the whole chain before it gives up. Each tail computer
    # still has a neighbour, so it cannot be told apart by its number of connections. Counting again from nothing takes longer still.
    deep, tails, extra = 40000 // divisor, 11000 // divisor, 2000 // divisor
    dice = Dice(1677)
    edges = [f"{i} {i + 1}" for i in range(1, deep)]
    broken = []
    for j in range(tails):
        at, u = 1 + j * 13 % deep, deep + 2 * j + 1
        edges += [f"{at} {u}", f"{u} {u + 1}"]
        broken.append(f"{at} {u}" if j % 4 else f"{u} {at}")
    # Spare connections past one computer of the chain: losing one splits nothing.
    spare = [f"{i} {i + 2}" for i in (1 + k * 13 for k in range(extra))]
    edges += spare
    for k, s in enumerate(spare):
        broken.insert(dice.number(0, len(broken)), s)
    return "\n".join([f"{deep + 2 * tails} {len(edges)} {len(broken)}", *edges, *broken]) + "\n"

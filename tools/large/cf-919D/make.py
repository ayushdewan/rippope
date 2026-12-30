from shared import Dice, repeat

ID = "cf/919D"
SIZE = "20,000 nodes"
LIMIT_MS = 3000
SMALL = 625


def make(divisor=1):
    # Slow: from every node there are edges to the two before it, so the number of paths grows like the Fibonacci numbers and walking
    # them all never ends. The edges stand in the wrong order for going through the list again and again until nothing changes.
    n, dice = 20000 // divisor, Dice(919)
    letters = "".join(chr(97 + dice.number(0, 25)) for _ in range(1000))
    edges = [f"{i} {j}" for i in range(2, n + 1) for j in (i - 1, i - 2) if j]
    return "\n".join([f"{n} {len(edges)}", repeat(letters, n), *edges]) + "\n"

from shared import Dice, line

ID = "cses/2084"
LIMIT_MS = 1000
SIZE = "90,000 levels"
SMALL = 12


def make(divisor=1):
    # Slow: the strengths rise evenly and the factors drop ever more slowly, so the best last kill before a level is often far
    # back. Trying every earlier level, or walking back until the factor alone costs too much, looks at most of the pairs.
    n, dice = 90000 // divisor, Dice(2084)
    top = 99999
    s = sorted(max(1, min(top, i * top // n + dice.number(0, 2))) for i in range(1, n + 1))
    f = sorted((max(1, 1 + (top - 1) * (n - i) ** 3 // n ** 3) for i in range(1, n + 1)), reverse=True)
    return f"{n} {top + 1}\n{line(s)}\n{line(f)}\n"

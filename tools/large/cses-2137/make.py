from shared import Dice

ID = "cses/2137"
SIZE = "a 900 × 900 grid"
LIMIT_MS = 1000
SMALL = 6


def make(divisor=1):
    # Slow: about half of the squares are black, so each of the 400,000 pairs of rows has about 225 shared black columns,
    # and a walk over pairs of columns or squares has nothing to skip.
    n, dice = 900 // divisor, Dice(2137)
    rows = ["".join("1" if dice.number(0, 1) else "0" for _ in range(n)) for _ in range(min(n, 150))]
    return f"{n}\n" + "".join(rows[i % len(rows)] + "\n" for i in range(n))

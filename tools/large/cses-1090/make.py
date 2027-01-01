from shared import Dice, line, repeat

ID = "cses/1090"
SIZE = "200,000 children"
LIMIT_MS = 1000
SMALL = 20


def make(divisor=1):
    # Few different weights: light children fill up long runs of the same weight, so whoever walks over seated children one by
    # one does it again and again. Some are too heavy to share a gondola with anybody.
    n, dice = 200000 // divisor, Dice(1090)
    block = [dice.number(70, 99) if i % 40 == 7 else 40 if i % 2 else 60 for i in range(999)]
    return f"{n} 100\n{line(repeat(block, n))}\n"

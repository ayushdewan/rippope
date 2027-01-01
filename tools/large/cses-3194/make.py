from shared import Dice, line, repeat

ID = "cses/3194"
SIZE = "200,000 numbers"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # Slow: all 200,000 rows one after another. The block is not a power of two long, so no row becomes all zero.
    n, dice = 200000 // divisor, Dice(3194)
    return f"{n}\n{line(repeat(dice.numbers(3001, 1, 7), n))}\n"

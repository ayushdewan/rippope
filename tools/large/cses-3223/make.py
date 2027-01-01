from shared import Dice, line, repeat

ID = "cses/3223"
SIZE = "200,000 numbers and windows of 100,000"
LIMIT_MS = 1000
SMALL = 20


def make(divisor=1):
    # Slow: every step of the window compares the leaving and the entering number with all 100,000 others. The numbers are
    # 20,000 different ones, repeated, so no early exit helps and a table of values is long as well.
    n, k, p, dice = 200000 // divisor, 100000 // divisor, 20000 // divisor, Dice(3223)
    block = dice.different(p, 1, 99999)
    return f"{n} {k}\n{line(repeat(block, n))}\n"

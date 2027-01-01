from shared import Dice, line, repeat

ID = "cses/2113"
SIZE = "200,000 signal and 200,000 mask values"
LIMIT_MS = 1000
SMALL = 8


def make(divisor=1):
    # Slow: every one of the 4*10^10 pairs adds to some position; nothing is zero and nothing can be skipped.
    n, dice = 200000 // divisor, Dice(2113)
    # Mostly ones, with a larger value here and there: the answer then rises and falls in small steps and packs well.
    a, b = [1] * 1000, [1] * 999
    a[dice.number(0, 999)] = 7
    b[dice.number(0, 998)] = 5
    return f"{n} {n}\n{line(repeat(a, n))}\n{line(repeat(b, n))}\n"

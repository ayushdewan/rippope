from shared import Dice, line, repeat

ID = "cses/1143"
LIMIT_MS = 1000
SIZE = "90,000 hotels and 90,000 groups"
SMALL = 20


def make(divisor=1):
    # Slow: the first four fifths of the hotels are too small for every group but never full, so each search walks over them.
    # Every group is smaller than all before it, so no search can start where an earlier one for the same size or less ended.
    n, dice = 90000 // divisor, Dice(1143)
    small = n * 4 // 5
    hotels = repeat(dice.numbers(1000, 1000, 9999), small) + repeat(dice.numbers(997, 500000, 999999), n - small)
    groups = range(99999, 99999 - n, -1)
    return f"{n} {n}\n{line(hotels)}\n{line(groups)}\n"

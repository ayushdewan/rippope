from shared import Dice, line, repeat

ID = "cses/1643"
SIZE = "200,000 numbers"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # Gains and smaller losses take turns, so a sum started anywhere never falls below zero and no start can be given up early.
    # A huge loss near each end keeps the best stretch in the middle.
    n, dice = 200000 // divisor, Dice(1643)
    block = []
    for _ in range(500):
        block += [dice.number(10000, 99999), -dice.number(1, 999)]
    a = repeat(block, n)
    a[n // 50 + 1] = a[n - n // 50 + 1] = -10**9
    return f"{n}\n{line(a)}\n"

from shared import Dice, line

ID = "cses/2086"
LIMIT_MS = 700
SIZE = "3,000 numbers split into 1,000 parts"
SMALL = 5


def make(divisor=1):
    # Slow: trying every place for the last cut is n * n * k. The first number is larger than all the others together, so
    # walking back and stopping once the last part's square passes the best cost never stops early.
    n, k, dice = 3000 // divisor, 1000 // divisor, Dice(2086)
    values = [100000] + dice.numbers(n - 1, 1, 30)
    return f"{n} {k}\n{line(values)}\n"

from shared import Dice, line, repeat

ID = "cses/1644"
LIMIT_MS = 1000
SIZE = "200,000 numbers"
SMALL = 20


def make(divisor=1):
    # Mostly positive, so the running total climbs: the smallest total a subarray may start from is near the far end of the
    # window and drops out of it all the time. Window and number of windows are both about half of the array.
    n, dice = 200000 // divisor, Dice(1644)
    block = [-dice.number(1, 300) if dice.number(0, 9) == 0 else dice.number(1, 900) for _ in range(1009)]
    return f"{n} {n // 200} {n // 2}\n{line(repeat(block, n))}\n"

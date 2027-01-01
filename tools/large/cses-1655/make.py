from shared import Dice, line, repeat

ID = "cses/1655"
SIZE = "200,000 numbers"
LIMIT_MS = 700
SMALL = 20


def make(divisor=1):
    # Slow: every pair of ends, 20,000,000,000 of them. There is no early end.
    n, dice = 200000 // divisor, Dice(1655)
    return f"{n}\n{line(repeat(dice.numbers(8191, 0, 9999), n))}\n"

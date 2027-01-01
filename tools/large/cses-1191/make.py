from shared import Dice, line, repeat

ID = "cses/1191"
SIZE = "200,000 numbers"
LIMIT_MS = 1000
SMALL = 20


def make(divisor=1):
    # Seven parts are needed, so each part is tens of thousands of numbers long and there are as many places for the first cut.
    n, dice = 200000 // divisor, Dice(1191)
    a = repeat(dice.numbers(1000, 1, 9), n)
    return f"{n} {sum(a) * 10 // 65}\n{line(a)}\n"

from shared import Dice, line, repeat

ID = "cses/1189"
SIZE = "200,000 children"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # The running surplus round the table climbs and falls, so it takes many thousands of different values and the best
    # amount to send between the last child and the first is none that can be guessed.
    n, dice = 200000 // divisor, Dice(1189)
    half = n // 2
    up = [(dice.number(2, 9), dice.number(0, 7)) for _ in range(500)]
    a = repeat([u[0] for u in up], half) + repeat([u[1] for u in up], half)
    b = repeat([u[1] for u in up], half) + repeat([u[0] for u in up], half)
    return f"{n}\n{line(a)}\n{line(b)}\n"

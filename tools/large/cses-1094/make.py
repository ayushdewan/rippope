from shared import Dice, line, repeat

ID = "cses/1094"
SIZE = "200,000 numbers"
LIMIT_MS = 700
SMALL = 10


def make(divisor=1):
    # Whoever looks for the largest number before each place again has to read the whole beginning every time: a slowly
    # rising peak every few thousand places, everything else far below it. The total does not fit in 32 bits.
    n, dice = 200000 // divisor, Dice(1094)
    a = repeat([dice.number(1, 999) for _ in range(997)], n)
    for i in range(0, n, 5000 // divisor):
        a[i] = 50000 + i * divisor // 20
    return f"{n}\n{line(a)}\n"

from shared import Dice, line, repeat

ID = "cses/1662"
SIZE = "200,000 numbers"
LIMIT_MS = 700
SMALL = 10


def make(divisor=1):
    # Slow: all 2 * 10^10 pairs of prefixes have to be compared, even by a loop that only counts equal remainders (1.2 s, so the
    # limit is 0.7 s). The numbers are of both signs and up to 10^9, so the sums leave 32 bits.
    n, dice = 200000 // divisor, Dice(1662)
    block = dice.numbers(997, -999, 1000)
    for at, sign in ((5, 1), (6, 1), (7, 1), (500, -1), (501, -1), (502, -1)):
        block[at] = sign * (10**9 - at)
    return f"{n}\n{line(repeat(block, n))}\n"

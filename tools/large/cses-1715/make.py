from shared import Dice

ID = "cses/1715"
SIZE = "900,000 letters"
LIMIT_MS = 1000
SMALL = 45


def make(divisor=1):
    # Slow: binomial coefficients from Pascal's triangle, one row at a time, which is n^2 / 2 additions.
    # All 26 letters are there, the first one most often, so no binomial is trivial.
    n, dice = 900000 // divisor, Dice(1715)
    block = "".join("abcdefghijklmnopqrstuvwxyz"[min(dice.number(0, 29), 25) if i % 2 else dice.number(0, 25)] for i in range(997))
    return (block * (n // len(block) + 1))[:n] + "\n"

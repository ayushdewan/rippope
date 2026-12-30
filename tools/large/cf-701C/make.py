import string

from shared import Dice, repeat

ID = "cf/701C"
SIZE = "100,000 flats"
LIMIT_MS = 2000
SMALL = 20


def make(divisor=1):
    # Slow: the 52nd kind lives only in the last flat, so the search from every start runs to the end, n * n / 2 steps. Each start
    # finds a shorter way than the one before, so giving up at the length of the best one saves nothing.
    n, dice, kinds = 100000 // divisor, Dice(701), string.ascii_letters
    block = kinds[:51] + "".join(kinds[dice.number(0, 50)] for _ in range(949))
    return f"{n}\n{repeat(block, n - 1)}{kinds[51]}\n"

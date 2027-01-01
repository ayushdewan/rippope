from shared import Dice

ID = "cses/2214"
LIMIT_MS = 1000
SIZE = "a permutation of 300,000 numbers"
SMALL = 10


def make(divisor=1):
    # About 7 of 10 pairs are inversions: inserting the numbers one by one into a list then puts 250,000 of them near its front,
    # and swapping neighbours one inversion at a time takes 31 thousand million swaps.
    n, dice = 300000 // divisor, Dice(2214)
    pairs = n * (n - 1) // 2
    return f"{n} {pairs * 7 // 10 + dice.number(0, n)}\n"

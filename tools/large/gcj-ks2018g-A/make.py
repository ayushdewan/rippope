from shared import Dice, line

ID = "gcj/ks2018g-A"
SIZE = "7,000 numbers"
LIMIT_MS = 9000
SMALL = 5


def make(divisor=1):
    # Slow: n * n * n / 6 triplets, 57 billion in each case. Counting equal numbers together makes the first case small, but in the
    # second nearly all numbers differ.
    n, dice = 7000 // divisor, Dice(20187)
    # Half ones: more triplets than 32 bits hold, and every pair has a product in range, the most work for a right solution.
    small = [1] * (n // 2) + dice.numbers(n - n // 2, 2, 400)
    low = n * 2 // 7
    wide = [0, 0, 0, *range(1, low + 1), *dice.different(n - low - 3, 2001, 200000)]
    return "\n".join(["2", *(f"{n}\n{line(dice.shuffled(a))}" for a in (small, wide))]) + "\n"

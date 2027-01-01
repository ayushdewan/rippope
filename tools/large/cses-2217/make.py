from shared import Dice, line

ID = "cses/2217"
SIZE = "120,000 numbers and 110,000 swaps"
LIMIT_MS = 700
SMALL = 20


def make(divisor=1):
    # Counting again after each swap walks over all numbers. The positions swapped are among the first 9, only to keep the lines
    # short; the values that stand there follow each other, so the swaps change the count.
    n, m, dice = 120000 // divisor, 110000 // divisor, Dice(2217)
    width = min(9, n)
    front = dice.shuffled(range(n // 2, n // 2 + width))
    taken = set(front)
    # the others fall in short rising runs
    others = [v for v in range(n, 0, -1) if v not in taken]
    for i in range(0, len(others) - 1, 3):
        others[i], others[i + 1] = others[i + 1], others[i]
    swaps = [f"{1 + (i * 2 + i // 9) % width} {1 + (i * 4 + i // 83 + 1) % width}" for i in range(m)]
    return "\n".join([f"{n} {m}", line(front + others), *swaps]) + "\n"

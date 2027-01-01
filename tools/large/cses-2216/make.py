from shared import Dice, line

ID = "cses/2216"
SIZE = "150,000 numbers"
LIMIT_MS = 1000
SMALL = 20


def make(divisor=1):
    # The numbers fall from left to right in short rising runs, so there are about 75,000 rounds: going through the rounds costs
    # rounds times n, and looking each number up from the start of the array costs n times n / 2.
    n, dice = 150000 // divisor, Dice(2216)
    runs = [dice.number(1, 3) for _ in range(991)]
    out, top, i = [], n, 0
    while top:
        k = min(runs[i % 991], top)
        out.extend(range(top - k + 1, top + 1))
        top -= k
        i += 1
    return f"{n}\n{line(out)}\n"

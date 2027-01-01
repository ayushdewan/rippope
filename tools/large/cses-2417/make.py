from shared import Dice, line

ID = "cses/2417"
SIZE = "100,000 numbers"
LIMIT_MS = 1000
SMALL = 40


def make(divisor=1):
    # All values differ, so counting pairs of different values does not help: there are 5,000,000,000 pairs for a gcd each.
    n, dice = 100000 // divisor, Dice(2417)
    steps = [dice.number(1, 18) for _ in range(997)]
    at, x = 0, []
    for i in range(n):
        at += steps[i % 997]
        x.append(at)
    return f"{n}\n{line(x)}\n"

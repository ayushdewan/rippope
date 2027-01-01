from shared import Dice, line, repeat

ID = "cses/1142"
LIMIT_MS = 1000
SIZE = "150,000 boards"
SMALL = 20


def make(divisor=1):
    # Slow: the boards only get higher, so from every board the walk to the right goes to the end. All heights differ.
    n = 150000 // divisor
    return f"{n}\n{line(range(1000, 1000 + n))}\n"

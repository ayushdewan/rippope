ID = "cses/1072"
SIZE = "boards up to 10,000 × 10,000"
LIMIT_MS = 1000
SMALL = 25


def make(divisor=1):
    # Slow: every square of every board is looked at, about 330 billion squares. The largest n of the statement is the whole input.
    return f"{10000 // divisor}\n"

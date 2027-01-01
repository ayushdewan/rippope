ID = "cses/3175"
SIZE = "a permutation of 100,000 numbers"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # Slow: looking for the smallest free number from 1 again at every place. The input is one number, so only the size can be chosen.
    return f"{100000 // divisor}\n"

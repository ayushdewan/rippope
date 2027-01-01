ID = "cses/1733"
SIZE = "900,000 letters"
LIMIT_MS = 1000
SMALL = 30


def make(divisor=1):
    # Slow: each length is compared letter by letter. All letters are "a" but one "b" near the end, so nearly every length
    # fails only at that letter: about n^2 / 2 comparisons from the front, and still 5,000 a length from the back.
    n, after = 900000 // divisor, 5000 // divisor
    return "a" * (n - after - 1) + "b" + "a" * after + "\n"

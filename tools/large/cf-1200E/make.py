ID = "cf/1200E"
SIZE = "two words of 500,000 letters"
LIMIT_MS = 1000
SMALL = 20


def make(divisor=1):
    # Slow: every length from 500,000 down to 20,000 is tried, and each comparison sees nothing but equal letters until it meets
    # the b. Beginning at the other end is no way out: there 20,000 letters are equal.
    letters = 500000 // divisor
    tail = letters // 25
    return f"2\n{'a' * (letters - tail - 1)}b{'a' * tail} {'a' * letters}\n"

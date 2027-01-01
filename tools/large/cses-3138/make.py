ID = "cses/3138"
SIZE = "a string of 200,000 letters"
LIMIT_MS = 1000
SMALL = 20


def make(divisor=1):
    # Slow: grows a palindrome around every middle, one letter on each side at a time. In two long runs of one letter every
    # middle has a long palindrome, about 5,000,000,000 steps in all.
    n = 200000 // divisor
    left = n * 99 // 200
    return "a" * left + "b" + "a" * (n - left - 1) + "\n"

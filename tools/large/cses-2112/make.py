from shared import Dice

ID = "cses/2112"
SIZE = "a string of 200,000 bits"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # Slow: almost every character is 1, so there are nearly 2*10^10 pairs of ones, and every distance has to be counted in full.
    n, dice = 200000 // divisor, Dice(2112)
    s = ["1"] * n
    for start in range(0, n, 1000):
        for at in dice.different(3, 0, 999):
            if start + at < n:
                s[start + at] = "0"
    return "".join(s) + "\n"

from shared import Dice

ID = "cses/2115"
SIZE = "a string of 200,000 bits"
LIMIT_MS = 1000
SMALL = 8


def make(divisor=1):
    # Slow: nearly all characters are 1, so there are about 200,000 different numbers of ones and 2*10^10 pairs of them
    # (and as many substrings). The few zeros are unevenly placed, so no count follows from a formula in n alone.
    n, dice = 200000 // divisor, Dice(2115)
    block = ["1"] * 2000
    for at, run in zip(dice.different(5, 0, 1900), (1, 2, 3, 5, 9)):
        block[at:at + run] = ["0"] * run
    return ("".join(block) * (n // 2000 + 1))[:n] + "\n"

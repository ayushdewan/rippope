from shared import Dice

ID = "cses/2106"
LIMIT_MS = 1000
SIZE = "a string of 100,000 letters"
SMALL = 20


def make(divisor=1):
    # First 30,000 random letters, a or b: searching the rest of the string again from each of their places walks over all of it.
    # Then one letter 70,000 times: the longest repeat is 69,999 letters long, so lengths cannot be tried one after another, and
    # sorting whole suffixes compares tens of thousands of equal letters each time.
    n, dice = 100000 // divisor, Dice(2106)
    head = 3 * n // 10
    mixed = "".join("ab"[dice.number(0, 1)] for _ in range(head - 1))
    return mixed + "b" + "a" * (n - head) + "\n"

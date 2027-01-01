from shared import Dice

ID = "cses/2186"
SIZE = "a string of 200,000 letters"
LIMIT_MS = 1000
SMALL = 20


def make(divisor=1):
    # Three letters, evenly mixed: there are many special substrings at all lengths, so no start or length can be left out.
    n, dice = 200000 // divisor, Dice(2186)
    block = []
    for _ in range(n // 60 + 1):
        block += dice.shuffled("abc" * 20)
    return "".join(block[:n]) + "\n"

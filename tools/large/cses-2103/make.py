from shared import Dice, repeat

ID = "cses/2103"
SIZE = "100,000 letters and about 33,000 patterns"
LIMIT_MS = 1000
SMALL = 40


def make(divisor=1):
    # The text is one block of mostly a's over and over, so nearly every position looks like the start of a match.
    # The patterns are all different pieces of it, so nothing can be looked up again and each one has to be counted
    # over the whole text. The long ones bring in hundreds of different lengths.
    n, dice = 100000 // divisor, Dice(2103)
    block = "".join("b" if dice.number(1, 7) == 1 else "a" for _ in range(2000))
    text = repeat(block, n)
    twice = block + block
    found = {}
    total, limit = 0, 500000 // divisor
    for length in range(1, 600):
        found[twice[length * 3:length * 4]] = True
    total = sum(map(len, found))
    if divisor > 1:
        found, total = dict(list(found.items())[::divisor]), 0
        total = sum(map(len, found))
    for length in range(9, 60):
        for start in range(2000):
            piece = twice[start:start + length]
            if piece not in found and total + length <= limit:
                found[piece] = True
                total += length
    patterns = list(found)
    return "\n".join([text, str(len(patterns)), *patterns]) + "\n"

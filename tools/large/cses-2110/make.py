from shared import Dice, repeat

ID = "cses/2110"
SIZE = "100,000 letters"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # A long stretch that repeats every 12 letters, with a little unrepeated text at both ends. Two places in the
    # stretch agree for tens of thousands of letters, so comparing substrings or suffixes letter by letter is hopeless.
    n, ends, dice = 100000 // divisor, 1500 // divisor, Dice(2110)
    head = "".join("abcd"[dice.number(0, 3)] for _ in range(ends))
    tail = "".join("abcd"[dice.number(0, 3)] for _ in range(ends))
    return head + repeat("abaababbaaab", n - 2 * ends) + tail + "\n"

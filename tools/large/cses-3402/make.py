from shared import Dice, line

ID = "cses/3402"
SIZE = "190,000 numbers"
LIMIT_MS = 700
SMALL = 12


def make(divisor=1):
    # Slow: the table over the sorted array and the number of pairs has about n * n / 4 = 9,000,000,000 entries, and nothing in
    # it can be skipped. Greedy ways that look for the cheapest step one by one in a list do as much. Equal values come in odd
    # numbers, so that the last pairs of every size are not free and undo each other.
    n, dice = 190000 // divisor, Dice(3402)
    values, at = [], 1
    while len(values) < n:
        values += [at] * (2 * dice.number(3, 7) + 1)
        at += dice.number(1, 9)
    # the order in which they are written makes no difference to anybody who sorts
    return "\n".join([str(n), line(values[:n])]) + "\n"

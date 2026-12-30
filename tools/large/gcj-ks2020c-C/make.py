from shared import Dice, line, repeat, with_sum

ID = "gcj/ks2020c-C"
SIZE = "100,000 numbers"
LIMIT_MS = 5000
SMALL = 10


def make(divisor=1):
    # Slow: adding up every part of the array takes n * n / 2 steps, five times, and a table of squares instead of a root does not
    # change that. The sums stay small, except in the last case, where they climb to 20,000: a right solution tries every square up
    # to there for each place, which has to stay possible in Python.
    n, dice, cases = 100000 // divisor, Dice(2020), []
    for most, total in ((100, 3), (10, 3), (50, 3), (3, 0), (100, 200)):
        cases.append(f"{n}\n{line(repeat(with_sum(dice.numbers(1000, -most, most), total, -most, most), n))}")
    return "\n".join(["5", *cases]) + "\n"

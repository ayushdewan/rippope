from shared import Dice, line, repeat, with_sum

ID = "cf/1042D"
SIZE = "200,000 numbers"
LIMIT_MS = 2000
SMALL = 20


def make(divisor=1):
    # Slow: adding up every segment takes n * n / 2 steps, whatever the numbers are. Counting equal sums together does not help,
    # nearly all of them differ. A block adds up to t, so 199,000 segments are exactly t, which must not count as less.
    n, dice, t = 200000 // divisor, Dice(1042), -7
    block = [0 if i % 10 == 5 else dice.number(-99999, 99999) for i in range(1000)]
    return f"{n} {t}\n{line(repeat(with_sum(block, t, -99999, 99999), n))}\n"

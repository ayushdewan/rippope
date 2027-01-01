from shared import Dice, line

ID = "cses/1641"
SIZE = "5,000 numbers"
LIMIT_MS = 1000
SMALL = 5


def make(divisor=1):
    # Exactly one triple: all other values are 1 more than a multiple of 100, the three special ones end in 10, 30 and 60, and
    # no other mix of three adds up to a multiple of 100. Slow: three loops over about 2 * 10^10 triples. The three are in the
    # middle of the list, so loops from either end get far; the others lie on both sides of a third of the target, so a loop
    # over sorted values that breaks off when the sum is too large still has most of the work.
    n, dice = 5000 // divisor, Dice(1641)
    x = 1000000000
    values = [100 * dice.number(0, 6666665) + 1 for _ in range(n)]
    special = [333000010, 333100030]
    special.append(x - sum(special))
    for at, value in zip((n * 46 // 100, n // 2, n * 54 // 100), special):
        values[at] = value
    return f"{n} {x}\n{line(values)}\n"

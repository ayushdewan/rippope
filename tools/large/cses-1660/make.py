from shared import Dice, line, repeat

ID = "cses/1660"
SIZE = "200,000 numbers"
LIMIT_MS = 1000
SMALL = 20


def make(divisor=1):
    # Slow: from every left end, adding until the sum reaches x. Stopping there helps nothing: x is about half of the whole sum,
    # so each walk is about 100,000 long.
    n, dice = 200000 // divisor, Dice(1660)
    block = dice.numbers(1000, 1, 9)
    # x is the sum of 100,000 numbers in a row: with the block repeating, every start that fits has that sum.
    values = repeat(block, n)
    x = sum(block) * (n // 2 // 1000) if n >= 2000 else sum(values[: n // 2])
    return f"{n} {x}\n{line(values)}\n"

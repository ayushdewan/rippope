from shared import Dice

ID = "gcj/2008r1c-C"
SIZE = "500,000 signs"
LIMIT_MS = 15000
SMALL = 25


def make(divisor=1):
    # Slow: looking at all earlier signs for each sign takes n * n / 2 steps. In the first case nearly all signs differ, so grouping
    # equal ones does not help. The second has only 4,999 kinds, where equal signs must not count as rising.
    n, dice, cases = 500000 // divisor, Dice(2008), []
    for z in (999999937, 4999):
        x, y = dice.numbers(2, 10**8, 10**9)
        cases.append(f"{n} 100 {x} {y} {z}")
        cases += map(str, dice.numbers(100, 0, z - 1))
    return "\n".join(["2", *cases]) + "\n"

from shared import Dice, line, repeat

ID = "cses/1140"
LIMIT_MS = 700
SIZE = "80,000 projects"
SMALL = 20


def make(divisor=1):
    # Slow: a project looks at every earlier one. Every project lasts a good part of the whole time, so the last one that
    # ends before it starts is far back in the order of the ends, and also far from the first one.
    n, dice = 80000 // divisor, Dice(1140)
    block = []
    for _ in range(1000):
        length = dice.number(3000, 5500)
        start = dice.number(1, 9999 - length)
        block.append(f"{start} {start + length} {dice.number(100, 999)}")
    return "\n".join([str(n), *repeat(block, n)]) + "\n"

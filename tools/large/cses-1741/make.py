from shared import Dice, repeat

ID = "cses/1741"
SIZE = "40,000 rectangles"
LIMIT_MS = 1000
SMALL = 8


def make(divisor=1):
    # Slow: all edges are at different places, and the rectangles are wide and tall, so thousands are open at once and each
    # covers about half of all heights. They climb along a ragged diagonal band.
    n, dice = 40000 // divisor, Dice(1741)
    # the edges step by 20 and are shifted a little by a pattern that repeats, which also lets the file pack well
    noise = repeat([(dice.number(0, 9), dice.number(0, 9), 20 * dice.number(0, 99) + dice.number(0, 9), 20 * dice.number(0, 99) + dice.number(0, 9))
                    for _ in range(50)], n)
    w = 20 * n
    out = []
    for i, (a, b, c, d) in enumerate(noise):
        x = 20 * i - w // 2
        out.append(f"{x + a} {x + b} {x + w // 2 + c} {x + w // 2 + d}")
    return "\n".join([str(n), *out]) + "\n"

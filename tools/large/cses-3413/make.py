from shared import Dice, line, repeat

ID = "cses/3413"
SIZE = "a 1,090 by 1,090 grid"
LIMIT_MS = 650
SMALL = 10


def make(divisor=1):
    # Almost all A, so that squares and rectangles are huge, with a few other letters near the lower and right edges.
    n, dice = 1090 // divisor, Dice(3413)
    g = [["A"] * n for _ in range(n)]
    for i in range(1, 26):
        r, c = n - 1 - dice.number(0, n // 20), dice.number(0, n - 1)
        if i % 2:
            r, c = c, r
        g[r][c] = chr(65 + i)
    return f"{n} 26\n" + "".join("".join(row) + "\n" for row in g)

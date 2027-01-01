from shared import Dice, line, repeat

ID = "cses/3418"
SIZE = "a 500 by 500 grid"
LIMIT_MS = 1000
SMALL = 5


def make(divisor=1):
    # Almost all A, so that there are billions of frames, with a few other letters scattered and a small frame of B.
    # Slow: it goes through the frames one by one.
    n, dice = 500 // divisor, Dice(3418)
    g = [["A"] * n for _ in range(n)]
    for i in range(1, 26):
        g[dice.number(0, n - 1)][dice.number(0, n - 1)] = chr(65 + i)
    for i in range(n // 10):
        g[5][5 + i] = g[4 + n // 10][5 + i] = g[5 + i][5] = g[5 + i][4 + n // 10] = "B"
    return f"{n} 26\n" + "".join("".join(row) + "\n" for row in g)

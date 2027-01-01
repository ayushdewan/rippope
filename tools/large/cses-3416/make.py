from shared import Dice, line, repeat

ID = "cses/3416"
SIZE = "a 500 by 500 grid"
LIMIT_MS = 1000
SMALL = 5


def make(divisor=1):
    # C stands only in the first and the last column, so from almost every left column the plain walk has to go to the far
    # edge before it has all three letters, and from every right end the same the other way. Slow: that walk for every
    # pair of rows and every left column.
    n, dice = 500 // divisor, Dice(3416)
    rows = ["".join("AB"[dice.number(0, 1)] for _ in range(n)) for _ in range(min(n, 97))]
    out = []
    for i, row in enumerate(repeat(rows, n)):
        if i % 7 == 3:
            row = "C" + row[1:]
        if i % 11 == 5:
            row = row[:-1] + "C"
        out.append(row)
    return f"{n} 3\n" + "\n".join(out) + "\n"

from shared import line, repeat

ID = "cses/3219"
SIZE = "200,000 numbers and windows of 99,999"
LIMIT_MS = 650
SMALL = 16


def make(divisor=1):
    # The array repeats after k + 1 places, so a window holds all of one round but one place, and the mex is the number there.
    # The round takes turns between a low and a high number: a mex that is kept and moved up climbs half the round every other
    # window, and one that is searched from 0 walks further still.
    n, period = 200000 // divisor, 100000 // divisor
    block = []
    for v in range(period // 2):
        block += [v, period // 2 + v]
    return f"{n} {period - 1}\n{line(repeat(block, n))}\n"

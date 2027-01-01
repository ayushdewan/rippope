from shared import Dice, line, repeat

ID = "cses/1654"
SIZE = "100,000 numbers"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # Slow: comparing every pair of the 100,000. The values have few or very many bits, which is also the worst for walking over
    # all submasks and supersets. They repeat after 20,000 so that the answers pack: a player who counts equal values together
    # first can still pass, which the size limit of the file leaves no room to stop.
    n, dice = 100000 // divisor, Dice(1654)
    pool = [v for v in range(1, 1000001) if bin(v).count("1") in (3, 4, 5, 15, 16, 17)]
    block = dice.shuffled(pool)[:n // 5]
    return f"{n}\n{line(repeat(block, n))}\n"

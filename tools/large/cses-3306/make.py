from shared import Dice

ID = "cses/3306"
SIZE = "40,000 reserved and 40,000 free campsites"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # Slow: the reserved sites lie on a slanted line and the free sites far above it. Almost every reserved site is nearer
    # in x, and in y, than the best distance found, and for half of them or more the distance is the very same. Each free site
    # is one step farther out than the one before, so no search can stop because it cannot change the answer.
    n, dice = 40000 // divisor, Dice(3306)
    start = dice.number(n // 2, n // 2 + n // 20)
    reserved = [f"{x} {n + 1 - x}" for x in range(1, n + 1)]
    free = []
    for j in range(n):
        x = start + j * (n - start) // n
        free.append(f"{x} {n + 1 - x + n + 1 + j}")
    return "\n".join([f"{n} {n}", *reserved, *free]) + "\n"

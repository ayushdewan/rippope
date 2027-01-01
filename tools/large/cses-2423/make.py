from shared import Dice

ID = "cses/2423"
LIMIT_MS = 1000
SIZE = "100 grids of up to 99 by 99 squares"
SMALL = 10


def make(divisor=1):
    # Both sides odd and long: the grid cannot be cut into blocks of 2 by 3 alone, and placing one piece after another with
    # backtracking does not finish even one of them, whichever side it goes along.
    dice = Dice(2423)
    if divisor > 1:
        sizes = [(9, 9), (9, 11), (11, 9), (9, 15), (15, 9), (15, 15), (6, 5), (4, 6), (4, 7), (1, 3)]
    else:
        sides = range(51, 100, 2)
        sizes = [(99, 99), (99, 97), (97, 99)]
        every = [(n, m) for n in sides for m in sides if (n % 3 == 0 or m % 3 == 0) and (n, m) not in sizes]
        sizes += dice.shuffled(every)[:97]
    return f"{len(sizes)}\n" + "".join(f"{n} {m}\n" for n, m in sizes)

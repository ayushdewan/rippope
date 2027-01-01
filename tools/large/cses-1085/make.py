from shared import Dice, line, repeat

ID = "cses/1085"
SIZE = "100,000 numbers"
LIMIT_MS = 1000
SMALL = 10
PARTS = 50000


def make(divisor=1):
    # Large, uneven numbers and many short parts: the answer lies far above both the largest number and the average part,
    # so no walk up from there gets there in time, one by one or from one overflowing part to the next.
    n, dice = 100000 // divisor, Dice(1085)
    block = [dice.number(1, 10**9) for _ in range(29989 if divisor == 1 else 997)]
    return f"{n} {PARTS // divisor}\n{line(repeat(block, n))}\n"

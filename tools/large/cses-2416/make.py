from shared import Dice, line

ID = "cses/2416"
SIZE = "100,000 numbers and 29,000 queries"
LIMIT_MS = 1000
SMALL = 20


def make(divisor=1):
    # Every second number is a new maximum and the one after it is lower, so both walking over the subarray and jumping from one
    # maximum to the next one are long. All queries are long, and no two share a first position.
    n, q, dice = 100000 // divisor, 29000 // divisor, Dice(2416)
    drop = dice.number(1000, 9000)
    x = [100000 + 10 * i if i % 2 == 0 else 100000 + 10 * i - drop for i in range(n)]
    # every query starts somewhere else, so what was walked from one start cannot be used again
    queries = [f"{1 + i} {n - i % 3}" for i in range(q)]
    return "\n".join([f"{n} {q}", line(x), *queries]) + "\n"

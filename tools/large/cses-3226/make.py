from shared import Dice, line, repeat

ID = "cses/3226"
SIZE = "90,000 numbers and 40,000 queries"
LIMIT_MS = 1000
SMALL = 15


def make(divisor=1):
    # Every query is 50,000 long and starts one further on, so walking over each range takes 2,000,000,000 steps. The numbers
    # lean a little upwards: the best subarray is most of the range, it changes from query to query and needs 64 bits.
    n, q, p, dice = 90000 // divisor, 40000 // divisor, 1000 // divisor, Dice(3226)
    block = dice.numbers(p, -400000, 500000)
    queries = "\n".join(f"{i + 1} {i + 50000 // divisor + 1}" for i in range(q))
    return f"{n} {q}\n{line(repeat(block, n))}\n{queries}\n"

from shared import Dice, line, repeat

ID = "cses/2419"
SIZE = "200,000 numbers"
LIMIT_MS = 1000
SMALL = 16


def make(divisor=1):
    # Building the rows takes 20,000,000,000 xors. Most numbers have one digit, to keep the input short; some are large.
    n, dice = 200000 // divisor, Dice(2419)
    block = [dice.number(10**8, 10**9) if i % 97 == 5 else dice.number(1, 9) for i in range(1009)]
    return f"{n}\n{line(repeat(block, n))}\n"

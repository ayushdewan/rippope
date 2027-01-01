from shared import Dice, line, repeat

ID = "cses/2184"
SIZE = "80,000 coins and 36,000 queries"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # The only small coins are 1, 1, 2, 3, 5, ... so the reachable sums grow slowly, one coin at a time. All other coins are
    # large but within reach at the end: the answer needs every coin of the query, and each query has nearly all of them.
    n, q, dice = 80000 // divisor, 36000 // divisor, Dice(2184)
    fib = [1, 1]
    while len(fib) < 39:
        fib.append(fib[-1] + fib[-2])
    block = [dice.number(3 * 10**7, 9 * 10**7) for _ in range(991)]
    coins = repeat(block, n)
    edge = n // 100
    for i, f in enumerate(fib):
        coins[n // 3 + i * 17] = f
    # one step of the ladder stands near the start: a query that begins after it stops there
    coins[edge // 10 * 9], coins[n // 3 + 33 * 17] = fib[33], coins[0]
    asked = [f"{1 + i * 7 % edge} {n - i * 13 % edge - i // edge % 7}" for i in range(q)]
    return "\n".join([f"{n} {q}", line(coins), *asked]) + "\n"

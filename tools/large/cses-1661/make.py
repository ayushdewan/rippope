from shared import Dice, line, repeat

ID = "cses/1661"
SIZE = "200,000 numbers"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # Slow: every one of the 2 * 10^10 subarrays has to be looked at, numbers are negative too, so no loop may stop early.
    # The sums leave 32 bits, and many subarrays reach x because the block comes again and again.
    n, dice = 200000 // divisor, Dice(1661)
    block = dice.numbers(997, -900, 1000)
    for at, sign in ((5, 1), (6, 1), (7, 1), (500, -1), (501, -1), (502, -1)):
        block[at] = sign * 10**9
    a = repeat(block, n)
    x = sum(a[1000:1000 + n // 3])
    return f"{n} {x}\n{line(a)}\n"

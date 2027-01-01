from shared import Dice, line, repeat

ID = "cses/3195"
SIZE = "200,000 numbers"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # Slow: 131,071 rows lie between the bottom and the wanted one, all ones in binary, so the xor over its parts is long too.
    n, dice = 200000 // divisor, Dice(3195)
    d = (1 << (131071 // divisor).bit_length()) - 1
    d = min(d, n - 1)
    return f"{n} {n - d}\n{line(repeat(dice.numbers(3001, 1, 999), n))}\n"

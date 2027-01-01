from shared import Dice, repeat

ID = "cses/2072"
LIMIT_MS = 675
SIZE = "200,000 letters and 200,000 operations"
SMALL = 20


def make(divisor=1):
    # Slow: every cut is near the front, so rebuilding the string moves nearly all of its letters.
    n, q, dice = 200000 // divisor, 200000 // divisor, Dice(2072)
    s = repeat("".join(chr(65 + dice.number(0, 25)) for _ in range(997)), n)
    ops = []
    for _ in range(1499):
        a = dice.number(1, 2)
        ops.append(f"{a} {dice.number(a, 9)}")
    return "\n".join([f"{n} {q}", s, *repeat(ops, q)]) + "\n"

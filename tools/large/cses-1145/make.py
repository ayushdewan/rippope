from shared import Dice, line, repeat

ID = "cses/1145"
LIMIT_MS = 1000
SIZE = "160,000 numbers"
SMALL = 20


def make(divisor=1):
    # Slow: the first half rises, so the answer is long from the middle on. The second half lands in the middle of it, far from
    # both ends of the list of smallest last numbers, and every tenth number there is higher than all before it.
    half, dice = 80000 // divisor, Dice(1145)
    first = range(10000, 10000 + half)
    second = repeat(dice.numbers(997, 10000 + half * 4 // 10, 10000 + half * 6 // 10), half)
    for i in range(9, half, 10):
        second[i] = 10000 + half + i // 10
    return f"{2 * half}\n{line(list(first) + second)}\n"

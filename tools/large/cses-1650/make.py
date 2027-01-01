from shared import Dice, line, repeat

ID = "cses/1650"
SIZE = "200,000 numbers and 87,000 queries"
LIMIT_MS = 700
SMALL = 20


def make(divisor=1):
    # Slow: every query walks over nearly the whole array. Both ends move, so no two queries are the same.
    n, q, dice = 200000 // divisor, 87000 // divisor, Dice(1650)
    values = repeat(dice.numbers(1000, 1, 9), n)
    queries = [f"{1 + i % 9} {n - i // 9 - i * 7 % 5}" for i in range(q)]
    return "\n".join([f"{n} {q}", line(values), *queries]) + "\n"

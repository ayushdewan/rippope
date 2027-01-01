from shared import Dice, line

ID = "cses/3304"
SIZE = "60,000 buildings and 50,000 queries"
LIMIT_MS = 1000
SMALL = 30


def make(divisor=1):
    # Slow: the heights rise, so a query sees almost every building of its range, and even jumping from one visible building
    # to the next takes one step for each of them. A few low buildings are hidden. Every range is nearly the whole row.
    n, q, dice = 60000 // divisor, 50000 // divisor, Dice(3304)
    low = [dice.number(0, 19) == 0 for _ in range(500)]
    h = [1 + i % 7 if i and low[i % 500] else i + 10 for i in range(n)]
    far = max(1, n // 12)
    queries = [f"{1 + i * 7 % far} {n - i % (far - 1 or 1)}" for i in range(q)]
    return "\n".join([f"{n} {q}", line(h), *queries]) + "\n"

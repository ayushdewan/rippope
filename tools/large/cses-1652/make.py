from shared import Dice

ID = "cses/1652"
SIZE = "a 700 × 700 forest and 50,000 queries"
LIMIT_MS = 1000
SMALL = 10


def make(divisor=1):
    # Slow: each query is nearly the whole forest, visited square by square. All queries are different.
    # (Sums of single rows would stay fast: the input can not hold enough queries to stop them.)
    n, q, dice = 700 // int(divisor ** 0.5), 50000 // divisor, Dice(1652)
    rows = ["".join("*" if dice.number(0, 2) else "." for _ in range(n)) for _ in range(50)]
    grid = [rows[i % 50] for i in range(n)]
    queries = [f"{1 + i % 7} {1 + i // 7 % 8} {n - i // 56 % 31} {n - i // 1736}" for i in range(q)]
    return "\n".join([f"{n} {q}", *grid, *queries]) + "\n"
